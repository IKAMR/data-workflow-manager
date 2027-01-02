# ToDo og videre plan

## v0.3.3 – DIAS SIP/AIC mot KDRS EPP (2026-12-31)

Grunnlag: main v0.3.2, commit `1fc6600b1361d230787fb17d8d3dd46ece7e4ca4`.
Tidligere validerings-, rapport- og Windows-akseptanse forblir åpen.

| Inkrement | Prioritet | Status / akseptansekriterium |
| --- | --- | --- |
| a1 | P0 | Implementert: ET-Producer-basert SIP/AIC med SWM-paritet for de 16 metadatafeltene, korrekt IP/AIC-logg, XSD, inventar og SHA-256. Selvstendig Qt-arbeidsflate på Bevaring, ingen aktiv-jobb-avhengighet. Samme pakkemotor i eksisterende Noark 5-operasjon. |
| a1 test | P0 | Automatisert lokalt: syntetiske pakkeregresjoner og eksisterende DIAS-tester; privat ET-referanse og a1-pakke har samme 5 kildefiler, 10 TAR-filer, 9 METS-referanser og 8 PREMIS-filobjekter. Full Windows test.bat, native Qt og faktisk EPP-ingest er åpne. |
| a2 | P0 | Implementert: felles virtuelt pakketre, eksplisitt Job/selvstendig, mapper/filer, gjenopptakbart lokalt utkast, SWM-/Work-forslag og SIARD-periode. Faktisk SWM 1.5.6: 18 TAR/17 METS/16 PREMIS; DWM med 15 identiske payloadfiler: 20/19/18. Ekstern kontroll rapporterer profilavvik uten å slakke produksjonskontroll. |
| a2 test | P0 | Syntetiske regresjoner og privat SWM-/ET XML/inventar; test native Qt og full Windows test.bat, jobb-reell Work, store/eksterne LOB-er og lange filstier. |
| a3 | P0 | Implementert: én–tre separate hovedmapper, rekursiv import, dra/slipp av flere filer/mapper og upakket SIP-rot, atomisk valgt inventar, utvid/sammenfold, SIARD-roller i utkast. Ferdig AIC/IP/TAR avvises som payload. |
| a3 | P0 | Implementert: native vindusknapper og Qt-eiersøk via QWidget.window; DBPTK-valideringsrapport i repository_operations/dbptk; organisert SWM eller referanseplassering. |
| a3 | P1 | Implementert: eksplisitt DWM-historikkvelger for mottaks-/uttrekkssnapshot og overføringsforsøk, beholder bytes og IDs, ingen automatisk flerjobblogg. Omfangsmerking er ikke identitetsattest; fremtidig full livsløpsmodell gjenstår. |
| a3 test | P0 | 66 målrettede tester lokalt: 64 bestått, 2 Qt hoppet over. Privat SWM-arbeidsmappe, 15 valgte payloadfiler inkl. DBPTK: 20 TAR/19 METS/18 PREMIS, bytekontroll bestått. Native Qt, full Windows test.bat, stor import og EPP-ingest må verifiseres. |
| Neste | P0 | EPP-ingest i testdepot fra både ET, SWM og DWM; kontroller registrert AIC, AIP-0, perioder, system, aktører, hendelser, mottak/kvittering og utkopiering. |
| Neste | P1 | Pakkeutkast v1 kan åpnes og lagres separat; senere pakkejobbregister, relativ/portabel stasjonsbinding, kontroll av rapportrevisjon og SHA-attester, vedvarende pakkehendelse. Behold full 47-feltmodell. |
| Neste | P1 | Samordne mottaks-, transfer-, Work- og pakkehendelser; teknisk detaljlogg og varig depotlogg som TXT/JSON(L), bevar event-ID, aktør og programversjon. Ikke automatisk inkluder flerjobblogger. |
| Neste | P1 | Generisk PREMIS og bevaringsutvalg: objektrelasjon, fixity, uendrede historiske agenter, tydelig rapportert kontra faktisk utført. Sentral base med idempotent, versjonert integrasjon senere. |
| Senere | P1 | Avklar full METS-mapping (inkl. alle øvrige felt) og eventuell egen Arkade 5 SIP/AIP-profil. Ikke bland skjemaer eller endre bevaringspraksis automatisk. |
| Senere | P2 | Utvid eksisterende eksterne referansekontroll til bredere profiler, full behandlingsproveniens og generasjoner; skille teknisk lokal validering fra depotaksept. |

Se [EPP-pakkekontrakten](integrations/dias/EPP-SIP-AIC.md) og
[DIAS metadatamapping](integrations/dias/DIAS-METADATA-MAPPING.md).

## v0.3.2 – sluttversjon og videre prioritering (2026-12-30)

Grunnlag: main og dev-0.3.2-alpha er identiske ved
`65b0148cf935218cd4e519d5f3272641a43378ba`. Siste alpha-test 23.12:
6700 kjørt, 6549 bestått, 151 hoppet over, 0 feil.
a1–a35 er samlet i [v0.3.2](RELEASE-v0.3.2.md).
Nedenstående alpha-planer er historiske; åpne akseptansekrav består.
Neste utviklingsversjon fastsettes av prosjekteier etter release.

| Prioritet | Oppgave | Status / akseptansekriterium |
| --- | --- | --- |
| P0 | Sluttversjon v0.3.2 | Versjonsidentitet uten alpha, release-notater og historikk; full Windows test.bat og releaseport før commit/tag/publisering. |
| P0 | Samlet faglig produksjonslinje | Verifiser reell produksjon/HIST/SIARD, kildetall, avvik, historikk, brev og vedlegg i valgte faktiske formater; RAP-/QA-punkter beholdes. |
| P0 | To skjermer, stabil Qt og revisjoner | GUI-244–247 / QA-035: 5 og 6 samtidig under merknadsredigering; korrekt modal eier, depotkladd, periode, kontekst, delgruppe og retur. |
| P0 | Work og eksisterende lagrede resultater | Verifiser stasjonsbytte, tilgang, brukerprofil, indekser, uendret kilde, gjenbruk og kontroll ved endret grunnlag. |
| P1 | Rapportens videre moduler og maler | Avklar fortsatt åpne R01–R22, tekstressurser, faglig sluttkontroll, eventuell Word-malimport og adressering/journalføring. |
| P1 | Skalerbart innsyn og kontekstanalyse | Mål store/minifiserte XML-er; sidevis analyse utover 1000 poster; eksterne aggregater kun ved eksakt dokumentert objektkobling. |
| P2 | Videre arkitektur | Flerbruker/klient-server og øvrige åpne funksjoner etter prosjektprioritering, ikke implisitt levert i v0.3.2. |

## a35 – parallelle arbeidsflater, XML-søk og kontekstanalyse

| Inkrement | Prioritet | Status og akseptanse |
| --- | --- | --- |
| a34 | P0 | Pushet cc5d8efb039709c2c53f3c3dd6d3b12798e9255e. Windows test.bat etter r02: 6693 kjørt, 6543 bestått, 150 hoppet over, 0 feil. |
| a35 | P0 | Implementert: steg 5 og steg 6 uavhengige, én aktiv gjennomgang, bundet jobb, eiermodal redigering. Fra steg 5: objekt-, XML-, PUID- og periodeinnsyn mens steg 6 er åpen. |
| a35 | P0 | Implementert: A48 XML-kriterier, M-ID via eksakt versjonert XSD, paginering, lesbar kontekst og eksakt node selv ved én linje. |
| a35 | P0 | Implementert: kildebundet kontekstanalyse, separate saks-/journal-/korrespondanseroller, arkivdel, klasse, år, status, avskrivning; delgruppe til eksisterende KS-register. |
| Neste | P0 | Full Windows test.bat og praktisk toskjermstest med åpen teksteditor, flere lesevinduer og diagrammer; verifiser stor/minifisert XML og konkrete DWM-funn, delgruppe, rapport og historikk. |
| Senere | P1 | Akseptanse og måling av ytelse for svært store XML-er; videre sidevis analyse utover 1000 poster og kontekstanalyse av aggregerte/eksterne funn når eksakte objektreferanser foreligger. Lederen skal aldri utledes fra dokumentflyt alene. |

## a34 – navigasjon fra hovedtall og standardverdiinnsyn

| Inkrement | Prioritet | Status og akseptanse |
| --- | --- | --- |
| a33 | P0 | Pushet 5f860385ecc9979e92d48f1157aedf4934de71d0. Windows test.bat: 6686 tester, 6537 bestått, 149 hoppet over, 0 feil. |
| a34 | P0 | Implementert: alle ni hovedtall fra steg 6 til riktig kontekst, liste/metadata/XML og eksisterende vurderingsarbeidsflate. Fysisk filregister på tvers av PUID; entydig kildekobling til dokumentobjekt. |
| a34 | P0 | Implementert: M-ID-grupper, referanseversjoner, deklarert versjon, verdier/antall, standardliste og eget teknisk kildegrunnlag. Katalog-/XSD-feltsti leder til eksakte forekomster og objekter; velg eksplisitt ved flere nivåer. |
| a34 | P0 | Implementert: stabil aktuell-fil-linje i dokumentindeks, breddeavhengig minimum før guidet vindusplassering. |
| Neste | P0 | Full Windows test.bat, native Qt på begge skjermer: maksimer/reduksjon og knapper i steg 6, 9 nivåer, faktisk kildeinnsyn M300/M082/M053/M500/M502, fil uten kobling og A52-dokument, lang/tom aktuell fil. |
| Senere | P1 | Gjennomgå øvrige mål-/fordelingsrader for kildeverifisert kontekstnavigasjon; videre rapportakseptanse og tidligere åpne workshop-punkter. |

## a33 – redaksjonell retting uten ny faglig vurdering

| Inkrement | Prioritet | Status og akseptanse |
| --- | --- | --- |
| a32 | P0 | Pushet c830dcd72e0ee3e37934d15aa0a9f320f4ab070b. Windows test.bat: 6676, 6525 bestått, 148 hoppet over, 3 feil (gamle forventninger til layout, lagring og modalitet). |
| a33 | P0 | Implementert: separat og atomisk KS-tekstkorreksjon, individuell eller felles pulje, opprinnelig faglig historikk uendret. Rapporten bruker gjeldende tekst. |
| a33 | P0 | Implementert: separat ingress-/hovedtekstkorreksjon i depoteditor (og begrunnelse for arkivdel); vedtak, status, dato, ansvarlig og historikk beholdes. |
| a33 | P0 | Rettet a32s tre rapporterte regresjonstester mot gjeldende funksjonelle krav. |
| Neste | P0 | Full Windows test.bat og praktisk Qt med reelle vurderinger: individuell retting, 35-medlemspulje, arkivdel og hele uttrekket, rapportforhåndsvisning og to skjermer. |
| Senere | P1 | Vurdere tilsvarende eksplisitt tekstkorreksjon for andre registre (struktur, sjekkliste, periode og eldre direkte KS-dialoger). |

## a32 – depotkladd, gruppevis revisjon og funninnsyn

| Inkrement | Prioritet | Status og akseptanse |
| --- | --- | --- |
| a31 | P0 | Committet/pushet; grunnlag 1cc327e4f78abc9f5fcee611b45bd05d242699b4. |
| a32 | P0 | Implementert: selvstendig depoteditor fra steg 5/7; behold kladd ved faglig navigasjon i andre vinduer, kontrollér uendret beslutning og grunnlag. |
| a32 | P0 | Implementert: revider eksisterende grupper i steg 6 med historikk og gjeldende eksakte medlemmer. |
| a32 | P0 | Implementert: dobbeltklikk på gruppe/enkeltfunn, kildeinnsyn, XML, objekt, M-ID, lagrede DWM/Arkade-resultater og PUID; dekomponer standardverdi- og Arkade-oppsummeringer. |
| Neste | P0 | Native Windows/PySide6 med to skjermer: kladd og navigasjon 5/6/7, rediger ferdig gruppe med filter Alle, test ekte 11 standardkontroller og individuelle forekomster, PUID og Arkade. Full test.bat og rapportakseptanse fra a29–a31 gjenstår. |
| Senere | P1 | Utvide frittstående editor til øvrige innganger i resultatsenteret; avklare separat flerbrukerlåsing. |

## a31 – workshop: hovedvurdering, ingress og arbeidsflate

| Inkrement | Prioritet | Status og akseptanse |
| --- | --- | --- |
| a30 | P0 | Committet/pushet; trinn 6 fast topp/bunn. Praktisk Windows-akseptanse fortsatt i GUI-TODO. |
| a31 | P0 | Implementert: separat ingress/hovedtekst i samme uttrekksvurdering; tidligere tekst fylles inn; hovedvurdering synlig i trinn 7. |
| a31 | P0 | Implementert: per-rapport vis ingress, hovedtekst øverst/senere/utelatt, frosset valg. Uavhengig av standardprofil/presentasjonsmal. |
| a31 | P0 | Implementert: tilpass venstre/høyre panel og kolonner i trinn 7 og rapportvalg; direkte eksakt omfang, forklar sperret og mulig motstrid, kort avviksstatus. |
| Neste | P0 | Full test.bat, desktop/DPI/splitter med reelle jobber; ingress og hovedtekst i faktiske Word/PDF/Writer-brev, ingen lekkasje ved utelatelse, verifiser konfliktvarsel i rapport og faglig godkjenning. |
| Senere | P1 | Eventuelt lagre visningsvalgene som profilstandard, ut over per-rapport-valg. Fortsett a29s åpne faglige produksjons-/HIST-/SIARD-akseptanse. |

## a30 – trinn 6: fast navigasjon og bunnfelt

| Inkrement | Prioritet | Status og akseptanse |
| --- | --- | --- |
| a29 | P0 | Committet/pushet; praktisk observert: dialogomfattende vertikal rulling i maksimert faglig gjennomgang skjuler topp eller bunnhandlinger. |
| a30 | P0 | Implementert: ikke bruk global scroll-reserve for review-rollen; faglig innhold i høyre faner har egen reserve. Behold fast topp, nivåmeny og responsivt bunnfelt. |
| a30 teststatus | P0 | 18 målrettede tester: 12 bestått, 6 hoppet over (PySide6 mangler); syntaks og lokal releaseport. Full Windows test.bat samt native Qt-regresjoner gjenstår. |
| Neste | P0 | Praktisk trinn 6 normal/maksimert, struktur-/avviksvei, alle faner, store tabeller, vindusendring/skrift/DPI og retur til trinn 5/7, inkludert smal skjerm. Tidligere a29 rapportakseptanse beholdes. |

## a29 – faglig og visuell sluttkontroll

| Inkrement | Prioritet | Status og akseptanse |
| --- | --- | --- |
| a28 | P0 | Committet/pushet. Windows testresultat ikke publisert i verifisert grunncommit. |
| a29 | P0 | Implementert: kort faglig brevforside med leveransereferanser, vurdering før omfang, faktiske vedlegg og uendret teknisk/faglig status. Brevfeltene er per rapport, ikke i profil. |
| a29 | P0 | Reelt lagret kontrollgrunnlag og to manuelle brev (produksjon og HIST) gjennomgått. Kontrollér faktisk filial av rapportmotor, vedlegg og frosset grunnlag; full faglig produksjon/HIST/SIARD-akseptanse krever tilhørende Work og bruker. |
| a29 teststatus | P0 | 186 rapport-/regresjonstester: 180 bestått, 6 hoppet over; siste målrettede kjøring 17: 16 bestått, 1 hoppet over. Reelt lagret grunnlag generert i standardomfang og alle tre presentasjonsmaler; ingen ny kontroll. |
| Neste | P0 | Windows test.bat, praktisk Qt og reelle utgaver i Word/Writer, faglig godkjenning av tekster og brev mot tilhørende produksjons-/HIST-/SIARD-leveranser. |
| Senere | P1 | Avklar import av Word-mal, adresse-/journalintegrasjon og eksplisitt ferdigstilling/signering uavhengig av rapportutkast. |


## a28 – leveransekontekst og relasjoner

| Inkrement | Prioritet | Status og akseptanse |
| --- | --- | --- |
| a27 | P0 | Committet/pushet; full Windows test.bat PASS: 6641 kjørt, 6499 bestått, 142 hoppet over, 0 feil. |
| a28 | P1 | Implementert: eksplisitt kildebase (produksjon/HIST/annen/ukjent), migrering/metode/aktør/dato/kilde, relaterte Noark-/SIARD-uttrekk og dokumentversjoner, med angitte kildereferanser. |
| a28 | P0 | Implementert: jobb- og revisjonsbundet Work-lagring; separat rapportvalg; R08/R09/R15 og a26-felt; frosset kontekst og avtrykk, eksport sperres ved endret kontekst. Ingen sammenblanding av kontrollgrunnlag, tellinger eller vedtak. |
| a28 teststatus | P0 | 182 målrettede tester, 176 bestått, 6 hoppet over, 0 feil; faktisk HTML/PDF/DOCX, manifest og uaktuell forhåndsvisning kontrollert. |
| Neste | P0 | Full Windows test.bat, Qt-dialog, reell produksjon/HIST/SIARD, kildehenvisninger, faktisk Word/Writer og revidert kontrollgrunnlag. |
| a29 | P0 | Faglig og visuell ende-til-ende-akseptanse med reelle uttrekk og manuelle brev; avklar evt. Word-malimport og adressering. |

## a27 – rapportbygger, tekstbinding og brevmal

| Inkrement | Prioritet | Status og akseptanse |
| --- | --- | --- |
| a26 | P0 | Committet/pushet; full Windows test.bat PASS: 6635 kjørt, 6494 bestått, 141 hoppet over, 0 feil. |
| a27 | P0 | Implementert: eksisterende depotprofilbygger og rapportdialog med standard/tilpasset kapittelrekkefølge i ni R-grupper; hele genererte kapitler flyttes uten endring av grunnlag eller vedlegg. |
| a27 | P0 | Implementert: eksakt ordnet tekstbinding (ID/revisjon/SHA-256), standard/sammendrag/faglig brevutkast som profilvalg, samme portable format. Manglende ressurs sperrer generering; avklar import eller fjern binding eksplisitt. |
| a27 teststatus | P0 | 145 målrettede tester, 141 bestått, 4 hoppet over, 0 feil; faktisk HTML/PDF/DOCX og manifest kontrollert. |
| Neste | P0 | Native Qt/Windows test.bat, rekkefølge og profilbytte, import av manglende tekstrevisjoner, faktisk Word/Writer og visuell sammenligning med manuelle brev. |
| a28 | P1 | Levert, se a28 ovenfor. |
| a29 | P0 | Planlagt: faglig og visuell ende-til-ende-akseptanse mot reelle uttrekk, standardtekster og manuelle godkjenningsbrev. Vurder faktisk Word-malimport med avklart eksempel. |

## a26 – dynamiske felt og regelstyrte standardtekster

| Inkrement | Prioritet | Status og akseptanse |
| --- | --- | --- |
| a25 | P0 | Committet/pushet; register, valgfri sammendragsforside og direkte Enkel/Medium/Full. |
| a26 | P0 | Implementert: utfylling av allowlistede felt fra effektive rapportparametere, bundet Work og faktisk rapportidentitet. Ett deklarativt vilkår per revisjon, lik/ulik/oppgitt/mangler, forklarbart treff, ikke treff eller uavklart. |
| a26 | P0 | Implementert: vis kilde og forslag; rediger, bekreft eller utelat før generering. Frys forslag, kilder, revisjon, regelutfall og rapportbinding. Utelatte forslag lagrer ikke tekst eller feltverdier. Ingen ny beslutning. |
| a26 teststatus | P0 | 139 målrettede tester, 136 bestått, 3 hoppet over, 0 feil; faktisk HTML/PDF/DOCX og manifest kontrollert. |
| Neste | P0 | Windows test.bat, native Qt-flyt, gjenta generering etter endring i rapportparametre, Word/Writer, kuraterte virkelige standardtekster. |
| a27 | P0 | Levert, se a27 ovenfor. |
| a28–a29 | P1/P0 | a28 levert, se ovenfor; a29 faglig/visuell akseptanse mot reelle uttrekk og manuelle brev. |

## a25 – standardtekster, standardrapporter og kort sammendragsforside

| Inkrement | Prioritet | Status og akseptanse |
| --- | --- | --- |
| a24 | P0 | Pushet og full Windows test.bat PASS: 6621 kjørt, 6481 bestått, 140 hoppet over, 0 feil. |
| a25 | P0 | Implementert: lokal revisjonsbundet tekstressurs i eksisterende portable profilformat, innhold/R-modul/kategori/eier/språk/deklarerte felt, eksakt import/eksport uten overskriving, valg og frys av statisk tekst i rapport. |
| a25 | P0 | Implementert: Enkel/Medium/Full fortsatt direkte valg, LEGO-detaljer kan åpnes ved behov; valgfri kort ren sammendragsforside med dokumentert identitet, teknisk status og valgt samlet vurdering. Samme underliggende rapport, faglige detaljer og vedlegg. |
| a25 teststatus | P0 | Målrettet regresjon: 131 kjørt, 129 bestått, 2 hoppet over, 0 feil; faktisk PDF-førsteside og Word-struktur kontrollert. |
| Neste | P0 | Windows test.bat, Qt registerflyt, nye/gamle revisjoner, import/eksport og flere valgte tekster; faktisk PDF/Word/ODT, førsteside og vedlegg. Prøv alle tre standardomfang uten å åpne LEGO. |
| a26 | P0 | Levert; se a26 ovenfor. |
| a27 | P0 | Levert kapittelgrupper, tekstbinding og faste presentasjonsmaler; faktisk Word-malimport avklares senere. |
| a28 | P1 | Levert, se a28 ovenfor. |
| a29 | P0 | Planlagt: faglig og visuell akseptanse mot godkjenningsbrev/rapporter og reelle leveranser. |

A25 la inn register og fast sammendragsstruktur, ikke en ny
brev-/vedtaksmotor. Ingen automatisk tekstutfylling eller nye
formelle godkjenninger. Kuratering av felles standardtekster og
eventuell Word-malgjenbruk følger neste inkrement/akseptanse.

## a24–a29 – felles innholdsstyrt rapportmotor

| Inkrement | Prioritet | Status og akseptanse |
| --- | --- | --- |
| a24 | P0 | Implementert: harmonisert vedleggsoversikt i HTML, PDF, DOCX, ODT og rapportdialog; faktisk A–D og uavhengig E i dokumenter; frys oversikten og kontroller mot pakken. Kartlagt R01–R22 og målbildet i [Rapport-output](reporting/REPORT-OUTPUT.md). |
| a25 | P0 | Levert lokalt tekstressursregister og statisk tekstvalg (se a25 ovenfor). Gjenbruk eksisterende system- og depotprofiler; felles kuratering gjenstår; dynamisk feltbruk levert i a26. |
| a26 | P0 | Implementert: avgrenset deklarativ regel og kildebasert utfylling med redigerbare, bekreftede eller utelatte forslag. |
| a27 | P0 | Implementert: samme LEGO-bygger med rekkefølge av faktiske R-kapittelgrupper, tekstvalg og mal; effektivt oppsett fryses. Ingen parallell rapportmotor eller mottakerlogikk. |
| a28 | P1 | Levert, se a28 ovenfor. |
| a29 | P0 | Planlagt: ende-til-ende-akseptanse mot to reelle produksjons-/HIST-leveranser med tilhørende SIARD, samt andre systemtyper. Kontroller standardtekster, layout, årsvolum, dokumentversjoner, avvik, kildebelegg og faktisk eksport mot manuelle rapporter. |

Målbildet er ett verifisert rapportgrunnlag, én motor og ett
versjonert/frosset rapportoppsett. Brevformat kan ha et adresseringsfelt,
men leser/mottaker skal ikke velge faginnhold. Ikke innfør automatisk
godkjenning eller omskriving av tidligere beslutninger. Rammeverk og
teknisk kontrakt er fastlagt i a24; nye ressurser og tekstregler kommer
trinnvis, ikke i a24. Manuelle brev brukes som akseptansegrunnlag uten å
legge reelle leveransedata eller personopplysninger i repo.

## a23 – robust rapportopprydding

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| a23 | P0 | Implementert: skill verifisert rapport fra privat LibreOffice-profil og staging. Vent kort på stabil ODT og profillås, gjenta opprydding ved WinError 145, 5, 32 og 33. |
| a23 | P0 | Implementert: journalfør eksakt forlatt mappeidentitet lokalt og prøv automatisk igjen i bakgrunnen og ved neste oppstart. Ikke let etter andre mapper eller slett ferdig rapport, Source eller Work. |
| a23 | P0 | Windows test.bat PASS: 6618 kjørt, 6478 bestått, 140 hoppet over, 0 feil. Pushet testresultat fra 22.12.2026. |
| Neste | P0 | Praktisk generering/forhåndsvisning/eksport med ODT på klienten der WinError 145 ble observert; verifiser pakke og utsatte rester, også etter omstart. |
| Senere | P2 | Samordne portabel LibreOffice med SIARD Workflow Manager, behold separat profil og samme sikkerhetskontrakt. |

## a22 – registrering og senere flerbruker/klient-server

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| a22 | P0 | Implementert: obligatorisk lokal DWM-brukerregistrering ved første Qt-oppstart; kompletter tidligere profiler som mangler organisasjon/kortnavn, behold bruker-ID. Avbryt avslutter før arbeidsflate/arbeid. |
| a22 | P0 | Implementert: samme profil som Setup og faglig rapport. Verifiser lagrede fem felt før runtime-identitet og API opprettes. Ugyldig eksisterende profil må gjenopprettes, ikke erstattes. |
| Neste | P0 | Windows test.bat og ny Windows-bruker/ny klient: registrering, avbrudd, omstart, migrert profil og safe mode. |
| Senere | P1 | Flerbruker innenfor én Windows-konto: eksplisitt valg/bytte av aktiv DWM-identitet, synlig aktiv bruker, unik uforanderlig bruker-ID, håndter bytte og pågående arbeid. Frys bestiller/utførende i jobber, vurderinger, rapporter og logg. |
| Senere | P1 | Samordne flerbruker med eksisterende klient/server- og frontend/backend-plan: transportnøytral identitetskontrakt, sentral autentisering/autorisasjon, RemoteExecutor og server-jobbkø. Bruk samme jobb-/workflow-/executorlag. |

Lokal registrering er ikke autentisering. Ikke innfør brukerbytte,
serverprotokoll eller tilgangsmodell i a22. Jobbkøen skal senere
bevare identiteten ved innsending; bytte av aktiv klientbruker skal
ikke omskrive historikk eller identiteten i en pågående jobb.

## a21 – rapportidentitet, systemregister og dialoger

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| a20 | P0 | Praktisk observert på ett reelt uttrekk: steg 4–7, tre valgte faglige poster, HTML/PDF/DOCX/ODT og eksport av 17 filer; ikke full akseptanse for øvrige profiler/klienter. |
| a21 | P0 | Implementert: prefill fra eksisterende importerte leveransemetadata og brukerprofil, depotkontroll, obligatorisk komplett profil ved ny GUI-rapport; standard `repository_operations/report`. |
| a21 | P0 | Implementert: samme systemprofilregister med masseimport i DWM-format, entydig arv, lokal historikk og metadataavtrykk i rapportprosessen. |
| a21 | P0 | Implementert: felles applikasjonsfilter for modale dialoger, direkte eier og skjerm; separat 6/7-størrelse og valgbart infofelt høyre/nederst. |
| a21-r02 | P0 | Windows a21: 6597 kjørt, 6456 bestått, 1 feil, 140 hoppet over. Rapportmålets stisammenligning og test normalisert; ny full test.bat gjenstår. |
| Neste | P0 | Kjør full Windows test.bat; verifiser alle dialogtyper/nestede dialoger på flere skjermer, steg 5–7 og rapport på faktiske leveranser med/uten info.xml; sjekk rapportmål og dekning av alle LEGO-varianter. |
| Neste | P1 | Avklar konkret eksportformat fra sentralt fagsystemregister, innleveringsfelt for lokal systemhistorikk og konfigurerbart rapportmappenavn. |
| Senere | P2 | Samordne portabel LibreOffice med SIARD Workflow Manager; behold uavhengige formatvalg. |

## a20 – innholdsbasert rapport og LEGO-profiler

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| a20 | P0 | Implementert: én faglig rapport med fri innholdsprofil, roller og ett felles funnutvalg, uavhengig av leser. |
| a20 | P0 | Implementert: HTML alltid, PDF/DOCX/ODT uavhengig og synlig, E styrt av format; manglende LibreOffice sperrer bare ODT. |
| a20 | P0 | Implementert: samme effektive variant i rapportbygger, forhåndsvisning, dokumenter og manifest; kompatibel lesing av tidligere profiler og Work-vurderinger. |
| Neste | P0 | Native Windows/Qt: kontroller alle nivåer/profiler, LEGO-vedlegg og formatavkrysning før/etter forhåndsvisning; åpne faktisk HTML/PDF/DOCX/ODT. Full test.bat. |
| Neste | P1 | Faglig akseptanse av rapportenes innhold på reelt uttrekk og videre finpuss etter skjermbilder. |
| Senere | P2 | Samordne LibreOffice-kall og portabel Writer-distribusjon med SIARD Workflow Manager. Nå brukes DWM-kallet, med ordinær oppdagelse eller DWM_LIBREOFFICE. |

a20-r02: tre rapportregresjoner fra Windows-testen er rettet. Ny full
Windows-test gjenstår.

Tidligere krav til mottakerstyrte pakker nedenfor er historikk, ikke
aktive krav til ny rapport. Skjermingsansvar og faglig beslutningsprosess
er uendret.

## a19 – husk verifisert stasjon per jobbliste

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| a19 | P0 | Implementert: én åpning, husk lokalt og glem valg per jobbliste; verifiser fersk Work-identitet og stasjon før gjenbruk. |
| a19 | P0 | Automatisert syntetisk regresjon for omstart, endret/belagt stasjon, UID, tvetydighet, korrupt lagring, avbrudd og skrivefeil. |
| Neste | P0 | Native Windows/Qt: åpne fra flyttbar disk, husk, lukk DWM og åpne på nytt; glem og gjenta. Test kollegas klient og full test.bat. |

Praktisk kontroll: en senere levert Work-ZIP lot seg lese med 259
ZIP-oppføringer uten integritetsfeil; dette beviser ikke kollegas
tilgang eller hvilken pakkeoperasjon som ble utført. a18 er inkludert
i samlet a19-delta mot pushet a17.

## a18 – tydelig bekreftelse etter Work-reparasjon

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| a17 | P0 | Praktisk verifisert: UAC, syv foreslåtte objekter, DACL/SHA-256-journal bekreftet i skjermbilder, ordinær kontroll 252/256 med fire avvik → 259/259 med null avvik. Tre filer tidligere skjult i A260-mappen. |
| a18 | P0 | Implementert: resultatbanner med før/etter, aktivt antall, historiske lesbare markeringer, restavvik og ukjent dekning. |
| a18 | P0 | Inkludert tidligere a17-r02 eierrelativ modalplassering, som manglet i pushet a17. |
| Neste | P0 | Native a18 visuell akseptanse, faktisk 7-Zip-pakking og kollegas tilgang. |
| Senere | P1 | Samme DWM-visuelle stil i separat UAC-hjelper uten å svekke isolasjon, lesbar norsk DACL med advarsel ved bred forelderpolicy. |

Foreldrenes ACL er depotets policy; praktisk skjermbilde viste bred
tilgang. Ingen endringer av policy eller utvidelse av reparasjonsomfang i a18.

## a17 – kontinuitet i Work-tilgang og reparasjon

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| a17 | P0 | Implementert: behold alle observerte tilgangsavvik i dialogøkten gjennom reparasjonsplan, sperre og ny kontroll. Vis scope/feilobjekt og status i egne tabeller. |
| a17 | P0 | Implementert: også ordinær snapshot i UAC-dialog; ved stor liste beholdes hele tabellen i ordinær DWM, uten avkortet liste i UAC. |
| a17 | P0 | Implementert: verifiser lesbar sti positivt; behandle uobservert, manglende, fortsatt sperret eller nytt avvik separat. |
| Neste | P0 | Native Qt/Windows UAC, avslag, delvis reparasjon, ordinær og kollegas tilgang, 7-Zip; full test.bat. |

a16 er bekreftet pushet. Praktisk observert i a16: fire tilgangsavvik,
0 kontrollerte planobjekter, 2 sperrede filsett. Ingen bekreftet
reparasjon. a17 skiller de to tellegrunnlagene uten å svekke sperren.

## a16 – Work-tilgang, praktisk dialogforbedring

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| a16 | P0 | Sorterbar tabell, objekttype, navn, relativ sti, detaljfelt og norsk Lukk. Implementert; native Qt-akseptanse gjenstår. |
| a16 | P0 | Skille kontroll/undersøkelse/reparasjon; ny lesekontroll; eksakt valgt fil etter sortering og tydelige sperrer i reparasjonsplan. |
| Neste | P0 | Test reelle fire tilgangsavvik, UAC, reparasjon, ordinær lesetilgang, pakking og kollegas tilgang. |

a15 er committet og pushet. Bruker har praktisk observert automatisk
tilgangskontroll 252/256 lesbare og fire avvik: tre avleveringsfiler
og én A260-mappe. Ingen bekreftet reparasjon ennå.

## a15 – generell Work-tilgang og eksplisitt UAC

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| a15 | P0 | Automatisk lesende kontroll ved jobbåpning på klient, flyttet Work, gjenhenting og ny Work; lett ved gjenåpning. Implementert. |
| a15 | P0 | Full avgrenset inventering ved forespørsel, tilgang/fillås/mangler, antall og ufullstendig dekning. Syntetiske tester. |
| a15 | P0 | Gjenbruk a14s reparasjonskontrakt; enkel fil etter eksplisitt valg, og UAC for separat ny forhåndsvisning. Ingen automatisk ACL-endring. |
| a15 | P0 | Tilgangskontroll før rapportgenerering/eksport og norsk stasjonsbekreftelse. |
| Neste | P0 | Native test.bat, UAC godkjent/avbrutt/annen konto, kontroll som ordinær bruker, reell USB og 7-Zip; Qt og native delingstilgang. |
| Videre | P1 | Særskilt forvaltningsgodkjent policy for øvrige utilgjengelige mapper; ingen blind rekursiv reset. |

a14.3 er committet og pushet; bruker har observert korrekt E: → D:
med 19/19 deljobber bevart, samt reell Windows-tilgangsnekt på A260-mappe.
Årsak til opprinnelig DACL er ikke verifisert. Se [Work-kontrakt](JOBS-AND-BATCHES.md).

## a14 – gjenbruk på tvers av Windows-klienter (2026-12-22)

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| a14 | P0 | Faktisk stasjon ved åpning, UID-/stioppslag, ingen alias og ingen blokkering på grunn av opptatt gammel bokstav. Implementert; syntetisk verifisert. |
| a14 | P0 | Jobblokasjon for historiske kilde-/evidensreferanser, Source/XML, A29, objektindeks og rapportbinding. Beholder originale evidensfiler. |
| a14 | P0 | Rettet Windows-staging for A260 og avleveringsvalidering; ingen automatisk ACL-endring. |
| a14 r03 | P0 | Eksisterende Work: avgrenset ACL-kontroll og uttrykkelig arv-reparasjon, DACL-backup, SHA-256 og lokal journal. Implementert og syntetisk testet; native Windows og annen bruker gjenstår. |
| Neste | P0 | Native test.bat og to klienter med D:/E: (inkl. E: opptatt); bekreft 19/19, lesing, rapport, etterarbeid, ny lagring, pakking og tilbakeflytting. |
| Videre | P1 | Bredere historisk portabilitetsaudit, v1–4, flyttet mappestruktur og ACL-diagnose for andre Work-artefaktfamilier. |

Kontrakt: [Jobber og batcher](JOBS-AND-BATCHES.md).

## a13 – samlet lokal datalagring (2026-12-22)

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| a13 | P0 / DATA-01–06 | Implementert: én DWM-datarot, automatisk gjenopptakbar migrering, sikkerhetskopier, Qt-preferanser, Setup-snarvei og isolerte tester. Syntetisk regresjon verifisert. |
| Neste | P0 | Windows: lukk alle gamle DWM-instanser, start a13, verifiser depot-/system-/rapportprofiler, logoer, bruker, Setup, gjentatt oppstart og full test.bat native. |
| Videre | P1 | Utestående a12-akseptanse og RAP-115 felles ressursregister; migrering er ikke ny ressursbase eller ny rapportmotor. |

Kontrakt: [Lokal datalagring og migrering](storage/USER-DATA.md).

## a12 – depotprofil og rapportbygger

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| a12 | P0/P1 | Depotprofil med separate KS/depot/intern-varianter Enkel/Medium/Full, låst Default, to logoer, ingress og selvstendige A–D/E, portabel profil. Implementert; se RAP-100–118. |
| Neste | P1 | Windows-klientakseptanse, virkelig rapportlayout, rapporthistorikk, felles ressursregister, periodeavstemming og øvrige åpne punkter. |

a11-observert fra hovedklienten: 20 + 35 kildeposter i to
samlevurderinger (første kildeoverskrift sier 19); 1 separat samlet
depotvurdering, 0 ordinære merknader. Disse enhetene må ikke summeres.
Et registrert vedtak om avklaring må ikke presenteres som godkjenning.

## a11 – rapportprofiler som gjenbrukbare byggeklosser

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| v0.3.2-a11 | P0/P1 | Profilvalg fremfor ny rapportmatrise hver gang, egne profiler med logo, standard per rapporttype, import/eksport, sletting av lokale systemprofiler og direkte eksport. Implementert; syntetisk testgrunnlag. Native klientakseptanse åpen. |
| Neste | P1 | Felles ressursregister/standardtekster og videre rapportforbedringer, se RAP-67–95 og RAP-96–99 i konsolidert backlog. |

a10 medium depot praktisk eksport: 15 filer, 14/14 manifest-hasher,
158/158 HTML-lenker, 98 kildeposter, 55 vurderte (20 + 35), 42
oppfølgingspunkter, 1 informasjon. PDF 25 sider inkl. E; DOCX/ODT
17 sider i LibreOffice. Registerfiler identiske med a9. Analyserte
eksportfiler, ikke verifisert originalt Work eller Windows Word.

## a10 – rapportakseptanse og faglige registreringer

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| v0.3.2-a10 | P0/P1 / RAP-60–66 | Gjenbruk lagret A12/A13 i Merknader/depot, synliggjør separate vurderingsenheter og mottakervalg; kompakt hovedrapport og korrigert dokumentflyt. Implementert, syntetiske tester. Retest Windows, begge mottakere og intern pakke. |

a9 medium depot: 15 faktiske filer, 14/14 manifestposter bekreftet,
158 HTML-lenker uten brudd. 98 kildeposter, 55 vurdert, 42 restpunkter
og 1 informasjonsfunn, PDF/DOCX/ODT kunne leses. Tidligere native
testport og praktisk verifikasjon av a10 i klient gjenstår.

## a9 – praktisk releaseport

| Inkrement | Prioritet | Status |
| --- | --- | --- |
| v0.3.2-a9 | P0/P1 / RAP-48–59 | Rapportdeling, oppfølging, avstemming, detaljmoduler og navigasjon implementert. Syntetiske rapporttester bestått; native testkontrakter oppdatert, full `test.bat native` og praktisk Windows-akseptanse åpne. |

- a8: Valgfri redigerbar LibreOffice Writer-rapport (.odt) for KS/depot/intern pakke, identiske moduler og frosset filmanifest. Krever lokal LibreOffice Writer; ingen ny Python-avhengighet.

## Gjeldende roadmap – 2026-12-21 (v0.3.2, workshop)

Utgangspunkt: ferdig v0.3.1 på `dev-0.3.2-alpha`. Mål: faglig
linje → depotvurdering → mottakeravgrenset rapport, uten ny kontrollmotor.
Behold tidligere praktiske QA-07/08/09/12-akseptansekrav. Finn uttrekk
fungerer godt ved workshop; behold og retest.

| Inkrement | Prioritet | Status og leveransemål |
| --- | --- | --- |
| v0.3.2-a1 | P0 / QA-06 | Implementert i delta: samlet vurdering av uvurderte funn, også ferdig faglig status; heluttrekk eller valgt arkivdel, direkte binding og bekreftet pulje maks. 100. Én HTML-merknad per valgt pulje og mottaker, individuelle A13-hendelser beholdes. r02: lesbare faglige temaer og samordning M052/N5.15, M053/N5.22, M054/N5.25 ved verifisert samsvar. r03 korrigerer fortsatt dobbeltføring: verifisert felles tema uten krav om objektidentitet; 19 DWM-forekomster og Arkade som kilde. r04: felles vinduspolicy for vurderingsdialoger, justerbare innholdsfelt og norsk Lagre/Avbryt. Bruker bekreftet r04 fungerer; a1 committet og pushet dd115fdc9a. |
| v0.3.2-a2 | P0 / MP-10/11, QA-08/09 | Implementert i a3-delta: «Vurdert – ingen merknad» for egnete beskrivende målerader; eksplisitt nivå og valgte uvurderte rader, ingen automatisk arv. Native praktisk akseptanse åpen. |
| v0.3.2-a3 | P0 / QA-05, MP-06 | Implementert i a3-delta: arkivdelens deklarerte start/slutt, opprettet/avsluttet, status og separat vurdert periode i trinn 5–7 og rapport. a3 committet og pushet, bekreftet av bruker; praktisk rapporttest førte til a4. |
| v0.3.2-a4 | P0 / QA-08/09/10/07 | Implementert i delta: samordning i verifisert arkivdel, gjenbruk av tidligere fellesmerknad for gjenstående kildepost, direkte merknadsvisning, filter/sortering, splitter/fokus, lesebasert oppslag i depotdialog, samlet rapportvalg, hovedvurdering først, HTML-vedlegg øverst, valgfrie samlede PDF/Word-filer og tydelig eksport. Native og A–D ende-til-ende gjenstår som akseptanse. |
| v0.3.2-a5 | P0 / QA-06/09 | Implementert: begge mottakerrapporter med faglig hovedstruktur, A–D, kildepostavstemming, PDF/Word og valgfritt E. Syntetiske regresjoner; native rapportakseptanse åpen. |
| v0.3.2-a6 | P0 / RAP-01–12 | Praktisk eksport av KS, depot og intern pakke med alle formater observert; 56 manifestførte filer og 394 HTML-lenker avstemt, 4 PDF og 4 DOCX lest. Delingsoversikter utdatert; native Word, varierte valg og test.bat fortsatt åpen. |
| v0.3.2-a7 | P0/P1 / RAP-13–27 | Implementert i delta: endelige mottakerinventarer og kontroll, intern startside, header, sideoppsett, systemprofil/lokal historikk, rådgivende varsel, faglige og tekniske hovedtall, navigasjon og eksport. Syntetisk regresjonsmatrise; native Windows/Word og full test.bat gjenstår. |
| v0.3.2-a8 | P0/P1 / RAP-28–47 | Implementert: søkbare systemprofiler, restpunkter og forslag til samlevurdering, depotlogo, rapportmoduler og frosset eksport. a7 depot/Middels avstemt: 13/13 hash, 108/108 lenker, 98/55/43 kildeposter. Native a8 og intern pakke, full test.bat gjenstår. |
| Neste inkrement | P1 / QA-03/04/05/12, EW | Retest KS, A265/A29, journal, PUID og indeksgrunnlag; P0 ved faktisk blokkering. |
| Påfølgende inkrement | P1 / QA-10/09 | Avstem IKA Rogaland v2.0 (20.11.2026, 30 punkter) mot A15, med versjon/anvendelighet; ikke erstatte Noark-validering eller automatisk besvare. |
| Deretter | P2 / QA-01/02, QA-07 | Native GUI, tegnforklaring, kolonnebredde og sluttakseptanse. |
| v0.3.2 | Releaseport | P0 og avtalte praktiske QA-krav akseptert, full test.bat og release_gate på siste alpha og ferdig release; øvrige restpunkter eksplisitt. |

Alpha-inndeling er foreløpig. Faktisk evidensblokkering prioriteres før
berørt faglig arbeid. QA-11 (stikkprøver, Unknown-underinndeling,
analysator og rapportmoduler) er ikke foran P0.

## Historisk roadmap – 2026-12-17 (v0.3.1)

Denne tabellen dokumenterer v0.3.1-serien; aktiv prioritering er v0.3.2 ovenfor.
Eldre milepælsplaner nedenfor beholdes som historikk, ikke som konkurrerende
gjennomføringsplaner. Se [konsolidert backlog](plans/DWM-BACKLOG-CONSOLIDATED.md)
for oppgaver og [etterkontroll og evidensavhengigheter](workflow/ETTERKONTROLL-OG-EVIDENSAVHENGIGHETER.md)
for tekniske kontrakter, eksisterende kode og akseptanse.

| Versjon | Prioritet | Status / leveransemål |
| --- | --- | --- |
| v0.3.1-a1–a8 | Fundament, struktur og faglig gjennomgang | Levert; a8 committet/pushet. Praktisk ren gjenstart etter a8-r04 bekreftet. |
| v0.3.1-a9 | Dokumentreferanser, PUID MIN/MAX og evidenslesing | Levert. Praktisk observasjon: tidligere Work viser nå verifisert A29 og lagret Arkade-grunnlag. Committet og pushet; full Windows-test ikke dokumentert her. |
| v0.3.1-a10 | Automatisk planlagt etterarbeid og selektiv klargjøring | Committet og pushet (4138a9f710). A265 planlegger eksisterende A29 etter A260 i nye DWM-profiler med Siegfried. Eksakt A210-binding og behovsstyrt klargjøring av eldre Work. Praktisk akseptanse og bredere EW-status/audit gjenstår. |
| v0.3.1-a11 | Stabilisering av trinn 6 / PUID | Committet og pushet, verifisert 44690e545c. Native Windows-akseptanse og brede restpunkter består. |
| v0.3.1-a12 | Konsolider Målbilde og navigasjon | Committet og pushet, verifisert c93482f55e. Revidert masterplan, syntetiske målbilder og dobbeltklikk i trinn 5. MP-01. |
| v0.3.1-a13 | Strukturvei og Analyse | Committet og pushet, verifisert 8078816aca (MP-02/03): fast nivåmeny 0–9, helhetsoversikter, direkte Analyse fra begge arbeidsveier og trinn 5, Enter i trinn 5. Pushet fulltest: 6 248 kjørt, 6 147 bestått, 101 hoppet over, 0 feil. Praktisk native akseptanse gjenstår. |
| v0.3.1-a14 | Avviksvei, vurderinger, fremdrift | Implementert i delta (MP-04/05): kildegrad og faglig status, gruppetreff/total, egen prioritet, begrenset gruppeavklaring, fremdrift, felles KS-inngang fra Analyse og synlig bokmerkekandidat. Committet og pushet, verifisert 7d5f3ed086; fulltest 6 254 kjørt, 6 152 bestått, 102 hoppet over, 0 feil. Native akseptanse gjenstår. |
| v0.3.1-a15 | Periode, journaler og sammenheng | Implementert i delta (MP-06): separate perioder/datofelt, journaler/sammenheng fra eksisterende målerader, kilde og hull, direkte Analyse og kontrollmatrise. Committet/pushet 9ae8f66318; fulltest 6 260 kjørt, 6 157 bestått, 103 hoppet over, 0 feil. Native akseptanse gjenstår. |
| v0.3.1-a16 | Samlet vurdering og rapport | Committet/pushet 9ed185ecdd (MP-07): trinn 7, rapportprosess, periode med årsantall. Pushet fulltest: 6 266 kjørt, 6 162 bestått, 104 hoppet over, 0 feil. Native akseptanse gjenstår. |
| v0.3.1-a17 | Stabilisering og GUI | Committet/pushet 655300b78e (MP-08 påbegynt): kompakt status, valgt omfang beholdes ved filter/oppdatering uten fallback, sperrede poster og sjekkliste filtrert, dokumentreferanser, årsvisning og regresjoner. Akseptanse i GUI-ToDo; full Windows-test og praktisk verifikasjon gjenstår. |
| v0.3.1-a18 | Strukturvei – praktisk skjermgjennomgang | Committet/pushet 7caf066f18; fulltest 6 279 kjørt, 6 172 bestått, 107 hoppet over, 0 feil. Start 0, videre til trinn 7, lesbare måleverdier, avgrensede andeler, dokument-/referanseavstemming, PUID-versjon og identifikasjonskategorier. Retter XPath-evaluering for tom journalstatus ved ny kjøring, ikke historisk evidens. Native akseptanse gjenstår. |
| v0.3.1-a19 | Direkte faglig vurdering i strukturveien | Committet/pushet 0cb74fe2c2; fulltest 6 286 kjørt, 6 178 bestått, 108 hoppet over, 0 feil. MP-10 nivå, målerad og objekt/egenskap med historikk og separat fremdrift. Native akseptanse gjenstår. |
| v0.3.1-a20 | Samlet rapportgrunnlag og tydelig navigasjon | Implementert i delta (MP-11): aktuelle strukturvurderinger med verifisert kilde, separat status/restpunkter i trinn 7, valg per mottaker i eksisterende frosset rapportprosess. a20-r02: samme kontrastfarge for Forrige/Neste på tvers av Qt-vinduer og profiler; egen lagringsrolle. Committet/pushet 2939b3a845; full Windows-test 6 292 kjørt, 6 183 bestått, 109 hoppet over, 0 feil. Praktisk skjermverifisering av navigasjonspar; to retur-/PUID-justeringer i a21. |
| v0.3.1-a21 | Praktisk akseptanse og releaseport | Committet/pushet 3ccf9f932e; fulltest 6 305 kjørt, 6 189 bestått, 116 hoppet over, 0 feil. Implementert: PUID og sentrale returknapper i kontrastfarge, kontekstriktig retur trinn 6/7 og syntetisk ende-til-ende-regresjon (MP-12). Full test.bat på kandidat og release, nye/eldre Work, store uttrekk, omfang, visning, avbrudd, normal avslutning, rapportsporbarhet gjenstår på Windows. Kun blokkerende feil utløser nytt inkrement. |
| v0.3.1-a21-r02 | Praktiske rettelser til a21 (samme runtimeversjon) | Ordinære snarveier, blå MIN/MAX, nøyaktig objektinngang og uavhengig objektnivåbytte. PUID rapportert fungerende; objektstopp ved Klasse observert, årsak på faktisk Work ikke verifisert. Native akseptanse av nivå 5–8, eventuelt eksplisitt gjenoppbygging av objektindeks, full test.bat og releaseport gjenstår. |
| v0.3.1-a22 | Samlet faglig vurdering – målbildet 17 | MP-13 committet/pushet bd7843d64d: helhetsvalg, ni temainnganger, låst KS-omfang uten sikker arkivdel, lagret konklusjon, eksisterende rapportsperrer og retur til restpunkt. Praktisk Windows-/rapportakseptanse og full test.bat gjenstår; a23 kun ved blokkerende avvik. Se [masterplanstatus](design-reference/noark5/MASTERPLAN-STATUS-OG-SLUTTAKSEPTANSE.md). |
| v0.3.1-a23 | PUID-register og periodeavstemming | Committet, verifisert c4919ef8eb084d3f925ef41c10e7faddd619617a: Work-verifisert gjenbruk, eksplisitt klargjøring, direkte årsdiagram og periodematrise i trinn 5–7; native akseptanse åpen. |
| v0.3.1-a24 | Felles vurderingsstatus | Committet/pushet 4206555edd; fulltest 6 324 kjørt, 6 206 bestått, 118 hoppet over, 0 feil (QA-08): felles eksakt depot-/periodestatus, egendefinert Work, isolert delstatus ved manglende KS, oppfriskning ved retur og vurderingslagring. Praktisk tverrmodusakseptanse av alle familier og store Work gjenstår; QA-09 neste. |
| v0.3.1-a25 | Integrert vurdert depotrapport | Committet/pushet 9dd9768; full Windows-test 6 340 kjørt, 6 222 bestått, 118 hoppet over, 0 feil (QA-09): standard depotutvalg, valgt faginnhold i hovedrapport, eksakt rapportgrunnlag og depotvedlegg A–D, separate beslutnings-/tekniske statuser, A23 frosset mottakerpakke. Eldre jobblisterapport holdes teknisk/periodisk. Native akseptanse med reelt Work gjenstår; QA-03/04 neste. |
| v0.3.1-a26 | Komplett skalerbar KS | Committet/pushet 95a22cc; full Windows-test 6 347 kjørt, 6 229 bestått, 118 hoppet over, 0 feil (QA-03): kanonisk A220 → verifisert import/A8 → A12, komplette sidevise funn og rapport, forekomstnøkler og kilderevisjon. Syntetisk 299/300/301/10 000, filtrering, gruppering, lagring, eksport, avbrudd og SHA-avvik testet. Native Windows, reelt eldre/stort Work og praktisk ende-til-ende-akseptanse gjenstår. QA-04 neste. |
| v0.3.1-a27 | A265/A29 og referanseavstemming | Committet/pushet 5eb4a56; full Windows-test 6 351 kjørt, 6 233 bestått, 118 hoppet over, 0 feil (QA-04): felles Work-verifisering, konkrete årsaker, direkte nivå 0/8/9 med separate A29/inventar/Arkade-rader og kategorifilter; 10 000 syntetiske absolutte referanser ved like totaler. Historisk planstatus er ikke evidensstatus. Reelt Work, native Windows, kvitteringshistorikk og ytelsesakseptanse gjenstår; QA-10 neste. |
| v0.3.1-a28 | Avviksorientert arbeidsvei og beslutningsflyt | Committet/pushet 6a83b4e; full Windows-test 6 358 kjørt, 6 239 bestått, 119 hoppet over, 0 feil (QA-10): valgt arkivdel/hele uttrekket, rapportbundne hovedtall og års-/periodevisning i avviksveien, direkte dokumentreferanser/PUID og uavklarte arkivdelkoblinger, sjekkliste/METS i trinn 6–7. Native ende-til-ende-akseptanse gjenstår; QA-01 neste. |
| v0.3.1-a29 | Felles vinduspolicy og tabeller | Committet/pushet 7a08b19; full Windows-test 6 365 kjørt, 6 245 bestått, 120 hoppet over, 0 feil (QA-01): trinn 5–7 forankres ved aktuell eier, normal standardramme 1600 logiske px / 90 % skjermhøyde, skjermtilpasset retur, justerbare kolonner, splitter og presis Qt-geometridiagnostikk. Native Windows, blandet DPI, skjermbytte, manuell maksimering og praktisk tabellakseptanse gjenstår; QA-02 neste. |
| v0.3.1-a30 | Årsdiagrammer | Committet/pushet 29a304d; full Windows-test 6 372 kjørt, 6 249 bestått, 123 hoppet over, 0 feil (QA-02): felles YearBarChart med fast tegnforklaring, Y-akse og rutenett; bare år/søyler ruller, valgt skalering over alle år, stabile seriefarger og bryting av kontroller. Bevarer talltabeller/kilder. Native Windows, zoom/DPI, tema og praktisk akseptanse gjenstår; QA-05 neste. |
| v0.3.1-a31 | Journal- og periodeavstemming | Committet/pushet d1db544; full Windows-test 6 381 kjørt, 6 258 bestått, 123 hoppet over, 0 feil (QA-05): eksakt lagret A130/A210/A250, I01/C16/H01–07/I02 og N5.59/60 separat, kildeutfall og antall, datospenn i periodematrise. Native Windows og reelle Work med journalfeil og eldre evidens gjenstår. QA-06 neste, ny beslutningskontrakt må avklares med eier. |
| v0.3.1-a32 | Gruppevurdering av gjentatte avvik | Committet/pushet 60303fd; full Windows-test 6 388 kjørt, 6 265 bestått, 123 hoppet over, 0 feil (QA-06 innen eksisterende kontrakt): avklar neste inntil 100 uvurderte direkte arkivdelbundne funn; eksakt forhåndsvisning, låst preflight, samme A13-ledger, stopp/delresultat og ny bekreftelse. Ingen masseaksept. Native akseptanse og eksplisitt eieravgrensning før release av eventuell ny beslutningskontrakt gjenstår; QA-12 (a33) neste. |
| v0.3.1-a33 | Indeksstatus og Innsyn (QA-12) | Implementert i delta: historisk åpning uten fullverifisering, eksplisitt kontroll, behovsstyrt A280 i Innsyn, fargekodede A270/A280-paneler, dekningsstolpe, tekniske detaljer og direkte feilfilter. Lokalt lagret status; annen klient uten cache viser historisk kjøremarkør/ukjent. Full Windows-test og native akseptanse gjenstår. Se [endringsforslag](plans/DWM-ENDRINGSFORSLAG-INDEKSSTATUS-A270-A280.md). |
| v0.3.1-a34 | Praktisk oppstartsfeil og målbilde trinn 5 | Implementert i delta: indekspopup kun ved A270/A280, forbedret uttrekksoversikt og årsdiagram, presisert status/periode. Praktisk a33: 54/54 deljobber på tre uttrekk. r02–r06: korrigerer kolonnefit og rulling, fire direkte ikonpresets, fokus, kompakt topp, horisontal årsgraf og arkivdelfilter; r04 retter pikselproporsjoner og skiller årsfordelingstopologien; r05 samler toppkontroller i én fast rad; r06 viser alle fire objektnivåer per arkivdel. Native akseptanse, videre faglige linjer → depotvurdering → rapport gjenstår. |
| v0.3.1-a35 | Dynamisk innholdsvalg i trinn 5 | Implementert i delta: ni temavalg, fire eksisterende layoutikonvalg, felles arkivdelomfang, lokal layoutlagring. Eksakt lagret A250/A130/Siegfried; r02 grafisk/tabellvisning, kompakt PUID, avskrivning og verdilister fra lagrede målinger; r03 selvstendige adaptive diagrammer med per-panel retningsvalg. Ingen ny analyse. Praktisk Windows-akseptanse åpen. |
| v0.3.1-a36 | Kompakte diagrammer og direkte depotfaglig oversikt | Implementert i delta: søylebredde og adaptive etiketter, eget valgbart merknads-/depotpanel fra A32/A24, direkte merknad og felles depotdialog, historikk, eksplisitt trinn 7 med datert KS-øyeblikksbilde. Ingen ny indeks ved passiv visning. r02: full bredde, adaptive søyler, separat statusvisning og tekst for uverifisert KS. Native Windows, test.bat og rapportakseptanse gjenstår. |
| Etter a35 ved behov | Praktisk sluttakseptanse og releaseport | Planlagt (QA-07): QA-12 funksjonell indeksakseptanse, native Windows, nye/eldre Work, store funnsett, A29, journal, PUID, skjermbytte og komplett rapport. Ny alpha bare ved behov; ikke release automatisk. |
| v0.3.1 (release) | Sammenhengende produksjonslinje og arbeidsbenk | Sluttversjonsdelta klargjort 2026-12-20 etter merge til main. QA-03/04/08/09/12 og øvrig praktisk sluttakseptanse beholdes åpne der ikke dokumentert; full test.bat på ren release før tag/publisering. |
| Senere / ved naturlig PUID-arbeid | Supplerende filfunksjoner og rapportmaler | QA-11: stikkprøver og valgfri Unknown-filendelseinndeling, ikke releaseblokkerende; DWM Unknown-analysator og konfigurerbare rapportmoduler som videre produktutvikling. |

**Prioriteringsrevisjon a33 (2026-12-17):** Praktisk observasjon av
automatisk kostbar SHA-256 ved passiv åpning av indeksstatus, samt
kodefunn om dokumentinventering ved Innsyn, fører til QA-12 før QA-07.
Rett først oppstart og gjenbruk, deretter layout/målbilde 24.
Obligatorisk verifisering ved faktisk bruk/kjøring beholdes; det er
ikke et krav å bygge A270/A280 for å godkjenne et uttrekk.
Eksisterende faglig vurderings- og rapportakseptanse består.
Denne dokumentasjonsrevisjonen alene endrer ikke programversjonen.

**Praktisk delakseptanse:** Målet er kunne vurdere, registrere, gjenfinne
og rapportere fra samme Work, deretter eksplisitt ta stilling til
godkjenning. Først QA-08/09. QA-03/04 tas foran eller mellom
disse hvis nødvendig for at verifisert vurderings-/rapportgrunnlag
kan åpnes; prioriter faktisk blokkering, ikke versjonsnummeret.
QA-10 kan avgrenses til fungerende snarveier og restpunkt/konklusjon
i eksisterende trinn 5–7 for praktisk delakseptanse. Ved tidsmangel utsettes
ikke-kritiske forbedringer, ikke sporbarhet, vurderingsintegritet
eller rapportkvalitet. Praktisk delakseptanse er ikke formell release.

**Planrevisjon:** Kodegrunnlag a23 `c4919ef8eb084d3f925ef41c10e7faddd619617a`;
forrige dokumentasjonscommit `705ce594767a0d34b0bc2b0c7f305756b2692835`
beholdes i historikk. QA-01–07 beholdes uendret i mål og
akseptansekriterier, men noen inkrementer flyttes. QA-08–11
utdyper vurderingsintegrasjon, rapport, arbeidsveier og senere
forbedringer. Nummerering er planlagt, ikke leverte alphaer.
Sjekkliste er generell, supplerer Noark-valideringen og fullføring
er ikke generell releaseport. Ingen ny kode leveres
med denne planoppdateringen.

**Retning:** Revidert masterplan 2026-12-15. Se [målbilder og kontrakt](design-reference/noark5/PRODUKSJONSLINJE-OG-FAGLIG-GJENNOMGANG.md).
Gjenbruk lagret, verifisert testgrunnlag. Skill teknisk kjøring, etterarbeid,
faglig vurdering og depotbeslutning. Ingen ny kontroll ved oppgradering,
ingen automatisk depotgodkjenning. A270/A280 beholder valg og ressursgrenser.
Tidligere planlagte periode- og rapportoppgaver er flyttet til a15/a16,
ikke fjernet. Inkrementene kan avgrenses etter kartlegging; ingen hopp
over akseptanse.

## v0.3.1-a9 – lagrede dokumentreferansekontroller og behovsstyrt register

a8 er committet og pushet ifølge bruker. a9 prioriterer praktisk verifisering
av trinn 6 før videre periodisering og faglig rapportering:

- Dokumentreferanser bruker eksisterende A29-dialog, med minimering,
  maksimering, skalerbar detaljdeling og lagrede Arkade Noark-testutfall først.
  N5.28/30/32/33/34 er eksakte katalogreferanser, ikke nye tester.
  A210-kilde, importmanifest og originalhash kontrolleres. Ikke dokumentert,
  ikke kjørt, delvis, rapportert feil og ikke relevant skilles; heluttrekkstall
  tilordnes ikke arkivdel. DWM XPath har ingen kartlagt direkte ekvivalent.
- A29 er supplerende objekt-/inventaravstemming, ikke Arkade-testresultat.
  Vis eksisterende referansedetaljer eller eksplisitt utilgjengelig status.
  Klargjøring er et eget valg med bekreftelse, aktivitet og avbrudd.
  Gjenbruk av lagret register krever ikke ny test eller automatisk bygging.
- PUID bruker eksisterende MIN/MAX og KS-integrasjon; lagrede
  Siegfried-formatgrupper er tilgjengelige før registeret er åpnet.
  Første åpning foretar kun cacheoppslag og verifisering; hvis register
  mangler, er klargjøring uttrykkelig og viser aktivitet/tid/avbrudd.
  Arkivdelsomfang krever entydig kobling; ingen feilaktig global statistikk.
- Bruker bekreftet ren gjenstart etter a8-r04. Behold avslutningslogg og
  eksisterende Qt-livssyklusrettelser, og test på nytt med a9.

**Videre plan (oppdatert):** Se [gjeldende roadmap](#gjeldende-roadmap--2026-12-15).
Native Windows-akseptanse gjenstår. Ingen automatisk depotgodkjenning.

## v0.3.1-a8 – struktur, metadata og relasjoner

a7 er committet og pushet på `dev-0.3.1-alpha`
(`8a645a0da6b93c059810da1a7902682d4cd6711d`). a8 viderefører trinn 6:

- Krav og dekning: versjonsbundet direkte XSD-feltreferanse for nivå 1–8,
  inklusive kjente spesialiseringer og arv, valg og min/maks; separat
  eksisterende delvis verifisert kravregister og individuelle testutfall.
  Ikke automatisk kobling mellom måling og normativt krav. Arkivdelsomfang
  arver ikke heluttrekkets testutfall.
- Utforsk objekter: gjenbruk av A37-indeks og sidevis hierarki, typer/status,
  system-ID og direkte metadata. Valgt objekts egenskaper kan merkes med
  vurdering og kommentar i eksisterende rapportbundne A4-register;
  filter og forrige/neste per egenskap. Tverrgående statusfilter for alle
  objekter og integrering av strukturfagstatus i samlet rapport gjenstår.
  Ingen ny faglig database.
- Eksplisitt, avbrytbar lesing av arkivstruktur.xml verifiserer direkte
  forekomstantall for ett valgt objekt mot eksisterende kildehash.
  Ingen ombygging av indeks eller ny hovedkontroll. XSD-valg, datatype,
  rekkefølge, alle sammensatte og gjentatte referanser er ikke kontrollert.
- Dokumentobjekt: deklarert størrelse mot filstat, valgfri hash for én
  entydig dokumentfil, lagret A29-identifikasjon der eksakt kobling finnes.
  Formatnavn/PRONOM sammenlignes ikke automatisk; valgt formatprofil a7
  beholdes. Manglende grunnlag er ikke null avvik.

**a8-r02 – praktisk forbedring av trinn 6:**
- Strukturorientert vei viser innhold og metadata direkte per nivå og omfang.
  Rapportens hovedtall og arkivdelidentitet er tilgjengelig også uten
  KS-indeks; lagrede A46-måleverdier og grupper vises i samme arbeidsflate.
  Tema-filter og flyttbar detaljdeling; funn og vurderinger i egen fane.
  Avviksorientert vei åpner funnlisten direkte med eksisterende vurderingsfilter.
- Krav og dekning skiller XSD-referanser, verifiserte krav og dokumenterte
  kontrollutfall. XSD-felt uten testkobling er ikke bevis på manglende
  kontroll. Kategoriantall vises, testutfall foretrekkes ved reelt grunnlag.
- Store eksterne analysefiler og normaliserte Arkade-resultatfiler
  strømleses over eksisterende 32 MiB-grense. Kun seleksjonsbinding og
  avgrensede testoversikter beholdes; SHA-256 av faktisk resultatfil
  kontrolleres. Delresultater forblir i evidensen; ingen ny kontroll,
  normative konklusjoner eller endring av formatprofil.
- Akseptanse: nivå Arkiv skal vise innhold selv med null KS-funn; bytt
  nivå/omfang, undersøk detaljer, bytt til funn og tilbake. Kontroller
  Krav og dekning med stor Arkade-fil, avbrudd og manglende grunnlag.
  Native Windows/PySide6 og ekte store uttrekk gjenstår.

**a8-r04 – PUID og avslutning:**
- Trinn 6 gjenbruker den aktive A46/A4/A5-PUID-arbeidsflaten (MIN/MAX,
  PUID-/filfiltrering, filevidens, merknader, utkopiering, supplert oversikt),
  ikke den tidligere separate a7-tabellen. Dokumentfilens Utforsk objekter
  og PUID / formatprofil åpner samme vindu. Ved behov kan eksisterende
  dokumentregister klargjøres etter eksplisitt bekreftelse.
- Tillegg i eksisterende hovedtabell: KS-status og KS-filter, begrunnelse
  i detaljverktøytips og direkte redigering i den felles KS-dialogen.
  Vurderingen lagres med eksisterende eksakt funnidentitet og rapportflagg;
  separate fil-/samlingsmerknader forblir uendret. Arkade PRONOM-observasjoner
  og Siegfried-filer er forskjellige antallsgrunnlag. Bare eksakt PUID-kategori
  i hele uttrekket og valgt Nasjonalarkivet-profil kobles; ukoblet grunnlag
  er ikke vurdert som fravær av avvik. Arkivdel og historisk RAF får ikke
  heluttrekkets KS-status.
- Qt-konsollbroen frakobles ved aboutToQuit, ikke fra QObject.destroyed;
  kjøreplanleggeren fjerner sine filtre og bruker lagret viewport med
  levetidskontroll. APP_SHUTDOWN og historiske varsler beholdes.
- Akseptanse: åpne PUID fra trinn 6, prøv MIN/MAX, filtre og filvisning;
  lagre og gjenåpne samme KS-funn, sjekk avgrenset omfang og historisk RAF.
  Kvitter gammelt avslutningsvarsel, lukk normalt og gjenåpne to ganger.
  Native Windows/PySide6 og ekte uttrekk må verifiseres.

**Historisk plan (erstattet av gjeldende roadmap):** a9 deklarert/observert periode, årsfordeling, journaler,
avskrivning, skjerming og endringslogg, samt utvidelse av kravkoblinger og
referanseavstemming. a10 samlet gjennomgangsdekning, restpunkter,
innarbeiding av objekt-/egenskapsvurderinger i faglig rapportgrunnlag og
trinn 7. Ingen automatisk depotgodkjenning. Windows-/Qt-akseptanse av
a8 med store uttrekk gjenstår.

## v0.3.1-a7 – dokumentkjede, referanser og formatvurdering

a6 er committet og pushet på `dev-0.3.1-alpha`
(`0ad92b7e79f4f29600ccbb8745bab978ef8d7177`).
a7 viderefører trinn 6 uten ny teknisk kontroll eller separat faglig register.
Windows-klientakseptanse av a7 gjenstår.

- **a7-r02:** Lokal avslutningsdiagnostikk i Applogg (APP_SHUTDOWN),
  Python-/Qt-feil under lukking og avslutning, kvitterbart varsel ved
  neste oppstart. Ingen endring av fagstatus, Source eller Work.
  Native Windows-test av lukking og gjenåpning gjenstår; native krasj
  og direkte konsollutskrift utenom hookene er ikke garantert fanget.

- **Dokumentbeskrivelse → dokumentobjekt → dokumentfil:** samlet opptelling
  med riktig omfang. Objekter og filer er ikke én-til-én; antallsdifferanse
  er ikke i seg selv et avvik. Måleverdier/typer bruker lagret dokumentgrunnlag.
- **Filreferanser:** A29-status og antall absolutte stier, manglende
  inventarmatch, tomme referanser og samlede observasjoner vises inline.
  Gjenbruk verifisert lagret A29, ingen automatisk bygging; ved fravær kan
  brukeren uttrykkelig klargjøre A29. Kategorier, XML-linje, objekt-ID og
  beskrivelse-ID via eksisterende sidevis referansedialog. Merknad/avvik
  registreres i eksisterende KS. Arkivdelfilter bruker bare entydig ID;
  observasjoner uten sikker tilordning beholdes i heluttrekket.
- **PUID / formatprofil:** egen ryddig tabell med PUID, navn, versjon,
  antall filobservasjoner, resultat mot valgt datert Nasjonalarkivet-profil
  og separat KS-status. Sortering og filter; åpne den eksakte eksisterende
  KS-posten for vurdering/kommentar. Akseptert PUID er ikke depotgodkjenning.
  Tabellen gjelder hele uttrekkets SHA-bundne PRONOM-statistikk; ikke
  arkivdeltall eller nødvendigvis unike filer. Historisk RAF separat.
- **Dekning:** skille mellom ingen lagrede funn i valgt kildestatus/omfang,
  eksisterende funn skjult av filter, og manglende eller delvis
  kontrollgrunnlag. Kontrollmotorenes tilgjengelighet er ikke full
  kravdekning per hovedområde. Manglende A29 er aldri null avvik.

### Historisk revidert plan a8–a10 (erstattet av gjeldende roadmap)

| Milepæl | Hovedprioritering | Gjenstående arbeid |
|---|---|---|
| a8 | Struktur, metadata og relasjoner | Nivå 1–8 med typer/statuser, spesialiseringer, obligatoriske felt, kardinalitet, system-ID og referanser. Første versjonsbundne krav-/dekningmatrise med dokumentert testutfall eller ikke kontrollert. Faglig vurdering per objekt/egenskap. Dokumentobjektets størrelse/hash/format mot faktisk evidens (ikke automatisk ny fulltest). |
| a9 | Periode, journaler og avstemming | Deklarert/observert periode, årsfrekvenser, løpende/offentlig journal, avskrivning, skjerming, endringslogg og videre kontrollmatrise. Kartlegg ukoblet/manglende evidens. |
| a10 | Samlet faglig vurdering | Felles gjennomgangsdekning, restpunkter, KS-rapport og beslutningsgrunnlag i trinn 7. Ingen automatisk depotgodkjenning. |

Eksisterende spesialistvisninger beholdes i Avansert modus. Neste
prioriteringer kan justeres etter klienttest. A280-kontrollpunkt og
A270-indeks skal ikke endres av denne gjennomgangen.

## Historikk: v0.3.1-a6 – masterplan for Enkel og Avansert modus

a5 er committet og pushet (ee4ad2e5f81f2d823baa07720924afb3b0b2a094).
a6 innfører en veiledet faglig arbeidsflate; ingen ny kontrollmotor eller
nytt vurderingsregister. Brukerens Windows-akseptanse gjenstår.

| Enkel modus | Formål |
|---|---|
| 1. Velg uttrekk | Source, identitet, info.xml, legg til/finn flere uttrekk når ikke kjøring. |
| 2. Arbeidsmappe | Work, lagring og binding til Source. |
| 3. Kontroller / kjør | Kontrollvalg, fremdrift, kjørelogg, Kjøredetaljer og valgfri indeksering. |
| 4. Oversikt | Teknisk status, Source/Work/kjøring, jobbliste. Ikke faglig godkjenning. |
| 5. Uttrekksoversikt | Identitet, omfang, arkivstruktur, arkivdeler, dokumenter/formater, kvalitet/avvik og KS/rapporter. |
| 6. Faglig gjennomgang | To arbeidsveier, struktur og funngrupper, felles KS-status, arbeidsrekkefølge og fortsett senere. |
| 7. Samlet vurdering (planlagt) | Faglig sammenfatning, KS, rapporter og depotbeslutningsgrunnlag. |

Trinn 5 er en innfelt arbeidsflate i hovedvinduet, ikke en startknapp
eller returside. Den maksimeres første gang uten lagret preferanse; vindusgeometri og
maksimering huskes separat i klientinnstillingene. Lukk uttrekksoversikt
returnerer til trinn 4; Startside, Avansert modus og trinn 1–4 gjenoppretter
ordinær geometri. Den vanlige automatiske vindustilpasningen beholdes. Layouten omflyter med tilgjengelig
bredde og effektiv skriftstørrelse, fra vertikalt oppsett til sideplasserte
tabeller og fire kort i bredden. Underordnede arbeidsflater returnerer til
samme oversikt; Spesialistvisninger er én sekundær meny nederst.
Kjøredetaljer forblir i trinn 3; Funnvurdering hører til kvalitet/avvik.
Finn flere Noark 5-uttrekk tilbys i Source/valg når kjøring ikke pågår,
ikke som en generell oppfordring på ferdig kontroll. Behold gamle
spesialistvisninger og innganger i Avansert modus, felles Work, jobbliste
og evidens. Ikke fjern funksjonalitet for å forenkle Enkel modus.

Trinn 6 åpnes direkte fra trinn 5 (og via Neste); en egen maksimal
faglig dialog låser valgt jobb og avsluttes tilbake til trinn 5, uten
mellomside. Velg arbeidsvei, omfang, hovedområde, kildestatus, fagstatus
og rekkefølge. Strukturløypen har Forrige/Neste område, måleverdier på
forespørsel og eksisterende objektutforsker med valgt arkivdel/nivå.
Avviksløypen viser grupper først, enkeltposter sidevis. Samme funnnøkkel
og eksisterende a13-vurderingsregister brukes begge steder. Hopp over
skriver ingen fagdata. Filter, side og valgt funnnøkkel huskes lokalt per
jobb og rapport-/indeksrevisjon, ikke ved endret grunnlag. Fremdrift
teller KS-funnposter med vurdering, ikke gjennomgåtte arkivobjekter.
Ingen gruppegodkjenning i a6; status for funnfrie objekter og samlet
vurderingsdekning planlegges videre. A29 og de eldre fagvisningene
beholdes som spesialistinnganger. Full kravdekning kan ikke utledes av
null funn; full krav-/dekningmatrise er videre arbeid a7–a9.
Praktisk a6 viser navigasjon og lagrede formatfunn, men delvis grunnlag og
tomme nivåer er ikke faglig akseptanse. a7–a9 skal vise nyttige måleverdier
og dekning direkte, med tydelig skille mellom manglende grunnlag, ingen
funn og ikke vurderte funn. Dokumentfilvisningen skal skille funnposter
fra antall berørte filer og gjøre PUID, format og antall særskilt lesbare.
r04 retter Qt-navnekollisjon i vindusplasseringen; klientretest gjenstår.

Formatgrunnlag: valgt datert Nasjonalarkivet-profil styrer aktive KS-funn fra
den SHA-verifiserte, valgte Arkade PRONOM-statistikken (alle PUID-er, ikke
bare historisk ugyldige). Akseptert PUID utløser ikke RAF-avvik; ikke-listet
og uidentifisert PUID gir faglig avklaring under Dokumentfil, ikke automatisk
Noark-feil. Historisk RAF og gamle vurderinger er uendret og kan fremdeles
leses i historisk kontekst. Profil-ID/hash og kildereferanse følger aktivt
grunnlag, sideindeks og KS-eksport. Uten entydig PRONOM-grunnlag vises det
som utilgjengelig; ikke som null avvik/godkjenning.

Videre klientverifikasjon fra a5: Windows/DPI, valgt jobb ved skifte, lesing av
1525_003 og historiske Work, sammenligning av profilens tellere og KS-rapport.
Native Windows-verifikasjon av responsiv layout, jobbskifte og
retur fra underordnede visninger, separat vindusminne og retur til
ordinær geometri gjenstår. Forenkling av tunge
spesialistflater er videre arbeid. DWM/Siegfried-only dekning, profilbruk i øvrige eldre tekniske
eksporter (inkl. historisk A260) og eventuelle supplerende PUID-vurderinger
må avklares uten å blande eller dobbelttelle kildeinventar. A270/A280 er
valgfritt etterarbeid og skal ikke startes for å åpne oversikten.

## Historisk plan for v0.3.1-a5–a10 (erstattet av gjeldende roadmap)

- a4: Integrert avviksvisning per Noark-hovedområde, kildebasert ruting, separate A29-observasjoner og direkte eksisterende KS-vurdering. Praktisk Windows-akseptanse gjenstår.
- a5 avsluttet ved brukerens commit og push; a6 veiledet gjennomgang implementert for utprøving. a7–a10 planlagt.
- A280: kontrollert avbrudd og verifisering av bevart kontrollpunkt rapportert bestått; gjenopptakelse etter ny oppstart, fullføring og nytt forsøk gjenstår.
- 18 kjente baseline-testfeil følges opp separat, uten å erklære grønn preflight.

| Milepæl | Planlagt hovedleveranse | Akseptanse / avgrensning |
|---|---|---|
| a5 | Felles uttrekksoversikt og enkel navigasjon; profilbasert KS | Windows-akseptanse, arkivdeler, faglig grunnlag og tydelig historisk evidens. |
| a6 | Veiledet faglig gjennomgang | Struktur-/avviksvei, eksisterende KS-status og kommentar, grupper, filtre, rekkefølge, sidevis navigasjon og klientlokal posisjon. Start med eksisterende kontroll-/dekningsstatus, ikke ny normativ regel. |
| a7 | Dokumentkjede og formatprofil | Dokumentbeskrivelse/objekt/fil, referanser inkl. absolutte stier, format/størrelse/hash mot verifisert evidens, tydelig A29 og krav-/dekningmatrise per versjon. |
| a8 | Arkivstruktur, metadata og relasjoner | Spesialiseringer, typer, statuser, obligatoriske felt, kardinalitet, standardverdier, system-ID, referanseintegritet og objektvurdering. |
| a9 | Periode, journaler og endringslogg | Årsfordeling, deklarert/observert periode, løpende/offentlig journal, avskrivning, skjerming og avstemming av faktisk metadata. |
| a10 | Samlet faglig vurdering og rapportering | Gjennomgangsdekning, KS-rapport og beslutningsgrunnlag i trinn 7; ingen automatisk depotgodkjenning. |


## Prioritert Noark 5-kvalitetssikring og godkjenning (uke 16.–20. november 2026)

**Hovedprioritet:** Fullføre pågående v0.2.1-arbeid med Noark 5 v3.1/4.0/5.0,
KDRS Query Standard/U1/U2, XSD-/XPath-verifikasjon og faktisk Saxon/lxml-
sammenligning før arbeidet med rapportene ferdigstilles. Ikke fremstille
teksttreff, XSD-validitet eller intern DWM-regresjon som normativ godkjenning.

1. **KDRS-paritet (aktiv):** Sammenlign identisk kildeuttrekk og dokumenterte
   KDRS/Saxon-resultater med DWM/lxml. Kartlegg Standard, U1 og U2 og spor
   avvik, ikke-sammenlignbare felt, historiske regelvarianter og filhash.
   a11.1 er foreløpig sammenligningsmotor; faktisk Saxon-kjøring og komplett
   resultatkartlegging er ikke verifisert.
2. **Kvalitetssikringsrapport (prioritert):** Bruk en frosset, identifisert
   resultatversjon til å dokumentere uttrekkets identitet, proveniens,
   datadekning, tekniske og faglige kontroller, avvik, begrunnede merknader,
   spørsmål til arkivskaper og svar/bekreftelser. Uavklarte eller ikke kjørte
   kontroller må fremgå; rapporten er ikke automatisk depotgodkjenning.
3. **Godkjennings-/ferdigstillingsrapport (prioritert):** Depotets beslutning
   bygger på kvalitetssikringsrapporten, kontrollplan, arkivskapers uttalelser,
   restavvik og eksplisitt faglig vurdering. Registrer beslutningsmyndighet,
   godkjent/ikke godkjent/med forbehold, forutsetninger, dato, journalreferanse
   og videre bevaringsløp. Ingen teknisk PASS gir automatisk aksept.
4. **Felles rapportgrunnlag:** Gjenbruk kanonisk resultat-/evidensmodell og
   eksisterende rapporttjeneste; ingen parallelle rapportdatabaser, ingen
   omskriving av Source eller tidligere Work-rapporter.

## Status etter v0.2.1-a16 og godkjent arbeidsretning

- **a15 (committet):** Felles arbeidsflate for depotets sjekkliste: 49
  manuelle kontrollpunkter, 8 faglige tekstfelter, Work/METS-kildesporing
  og separate mottakere i KS-/depotrapporter.
- **a16 (leveres til testing):** Bevart ytre info.xml og indre DIAS METS
  som separate, SHA-256-verifiserte Work-kilder; komplett tekst-/attributt-
  inventar for kildefiler innenfor dokumenterte størrelsesgrenser; de 47
  Arkade 5-feltene og de fire allerede eksisterende depotfeltene redigeres
  i samme Work-metadata; øvrige XML-forekomster har egne kildebundne Work-
  korreksjoner og append-only historikk. Like verdier vises nøytralt,
  ulike/endrede utheves. Se `docs/history/alpha/v0.2.1/NOARK5-DIAS-METADATA-V021-A16.md`.
- **a16.1 (GUI-opprydding etter a16-test):** 47 Arkade-felt som
  standardvisning, separate depotfelt, faglig gruppert tillegg fra METS,
  teknisk XML-inventar i egen visning. Begge METS-representasjonene har
  kildefelt per metadataelement med forventet plassering, faktisk
  forekomst når bevart kilde er importert, kildeidentitet og SHA-256.
  Se `docs/history/alpha/v0.2.1/NOARK5-DIAS-METADATA-V021-A16-1.md`. Dette er en retting
  over a16, ikke et nytt funksjonelt hovedtrinn.
- **a17 (plan):** Konfigurerbar **depotprofil** uavhengig av Noark-teknisk
  profil og DWM-brukeridentitet. Standard **Test Depot** med fiktive data,
  logo/ikon og headeroppsett `Small / Medium / Full`. Depotidentitet
  må aldri utledes automatisk fra METS `PRESERVATION` uten vurdering.
- **a18 (plan):** **Én** kanonisk depot-sjekkliste fremfor to parallelle
  DOCX-utkast. Bruk depotprofil for dokumentoppsett og velg eventuelt hvilke
  METS-data som skal vises i header. Sjekkpunktene gjenbruker faktisk evidens,
  men ingen kontroller blir automatisk godkjent.
- **a19 (plan):** Valg mellom en **Enkel**, lineær arbeidsflyt for kontroll
  og validering, og den eksisterende **Avansert** visningen. Begge bruker
  nøyaktig samme jobb, kontrollmotorer, Work og rapportgrunnlag.
- **a20 (plan):** Godkjenningsbrev med depotprofil, KS-/depotgrunnlag,
  dokumenterte restavvik og eksplisitt manuell faglig beslutning.
- **Supplerende:** Strømmebasert håndtering av svært store indre METS,
  arkivskapers svar/avvikshåndtering, differansevisning mellom flere
  kildeperioder, XML-innsyn fra funn, kontrast mellom dialoger og knappen
  `Åpne mappe` for genererte artefakter. Verifisert KDRS/Saxon-paritet
  og historisk Noark 5 v3.1/4.0/5.0-dekning fortsetter separat.

## Senere GUI-forbedringer og etterprøvbarhet (observert i a14-test)

Prioriteres etter pågående Noark 5-rapporter og faglig vurdering, og avklares
med prosjektansvarlig for implementering. Behold eksisterende Qt-rammeverk,
Work-struktur og skrivebeskyttede kildegrunnlag.

- **Åpne selve XML-forekomstene fra kontrollfunn:** Utvid detaljvisningen
  `KS / depot -> N5.15/N5.22 -> Vis XML-linjenumre og kildehenvisninger...`
  med lesbar visning av *faktisk element og noen kontekstlinjer* fra riktig
  `arkivstruktur.xml`, for eksempel de 20 registreringene for N5.22.
  Koble til test-ID, arkivdel/system-ID, dokumentert fil, linjenummer og
  riktig run/evidensversjon. Vis rad/linjevis navigasjon, evt. kopier
  utdrag. Original Source forblir uendret og skrivebeskyttet; verifiser
  tilhørighet og filidentitet for navigering, og si tydelig fra hvis
  kildefilen ikke er tilgjengelig eller er endret siden kontrollen.
  Ingen stille linjeoppslag mot en annen versjon av XML-filen.
- **Bedre visuell separasjon mellom dialogvinduer:** Operatøren mister
  oversikten når flere mørke vinduer stables. Utred smal, kontrasterende
  ytterramme/aktiv tittellinje (lysere i mørk modus, mørkere i lys),
  tydelig fokus for aktivt vindu og mer dempet inaktivt vindu. Prøv
  fargekontrast og Windows-tittellinjer i både lys og mørk modus.
  Full fargeinvertering av en bred ramme eller egne rammeløse vinduer
  er ikke et vedtatt tiltak. Bevar vanlig dra-/endre størrelse-/lukk-UI,
  dialog-parenting, tastaturnavigasjon og plassering på riktig skjerm.
- **Felles `Åpne mappe`-handling etter generering:** Der DWM lager rapport,
  eksport, evidens eller annen fil i Work/valgt destinasjon, vis en tydelig
  `Åpne rapportmappe` / `Åpne utdatamappe`-knapp ved siden av eventuell
  `Åpne siste rapportpakke`. Knappen skal åpne *den faktiske mappen* i
  filutforskeren, ikke bare `index.html`, og være deaktivert hvis
  stien mangler. Bruk en felles Qt-handling, ikke separate kopier av
  logikken. Ikke endre eller åpne Source for skriving.
- **Tydeligere kildeperiode i rapporter:** a14-testen av `1525_004` viser
  ulike oppgitte perioder: Arkade 5 `2005-01-24 - 2024-01-15`, Work/METS
  `2005-01-01 - 2022-02-01`, mens METS-beskrivelsen har `2008-2022`.
  Vis alle med kilde og datodefinisjon, og tilby faglig avstemming;
  ikke velg ett tidsrom automatisk eller kall forskjellene feil uten
  å dokumentere hvilken periode hvert felt beskriver.
- **Supplerende METS-kontekst også i a20 Full-rapport:** a14/a15 viser
  kildebundet Work/METS i KS-/depotutkastene, ikke i den etablerte
  tekniske a20 Full-rapporten. Vurder en lesbar kildemerket integrasjon
  der uten å duplisere rapportmodell eller påstå bekreftet identitet.

## Videre: gjenbrukbare avvikstilfeller og forslag til håndtering (etter a13)

- Registrer etter hvert **de vanligste, bekreftede avvikstilfellene** som egne,
  gjenbrukbare kasus. Hvert kasus skal angi relevant Noark-versjon, kravgrunnlag,
  test-ID og kontrollkilde, faktisk observert forhold, avvikstype og eksempler.
- Tilby tydelig **forklaring av hvorfor funnet er et avvik**, forslag til
  avvikstekst for kvalitetssikringsrapporten og mulige dokumenterte oppfølginger
  for depotet. Forslag skal kunne velges, redigeres eller forkastes av fagpersonen;
  ikke automatisk konklusjon, endring av uttrekk eller depotgodkjenning.
- Skill mellom en **gyldig metadata-/statusverdi** og et **avvik fra kravene til
  uttrekk/avlevering**. Behold originalt testutfall og uforandret kildeevidens.
- **Bekreftet eksempel N5.22 (1525_004):** Arkade 5 rapporterer korrekt `ERROR`
  for 20 journalposter med status `Journalført`. M053 omfatter `Journalført`
  som gyldig journalstatus, men ved uttrekk/avlevering skal journalpostene ha
  status `Arkivert` eller `Utgår`. At arkivdelen er aktiv gjør ikke funnet til
  en falsk positiv. Eventuell behandling/tilbakemelding til arkivskaper er en
  egen faglig prosess, ikke en omklassifisering av Arkades test.
- **Ikke implementer regel-/tekstbiblioteket i a13.** Ta arkitektur og
  prioritering opp med prosjektansvarlig før nye automatiske regler innføres.
- GUI-idé til senere: Vurdere om `Faglig vurdering` bør vise
  `Periodevurdering` og `Depotvurdering` som tydelige knapper fremfor bare
  nedtrekksmeny. Tilpass vindusstørrelse ved åpning eller tilby `Auto størrelse`.
  Ikke prioriter dette foran kvalitetssikring og rapportering.

**Utsatt ToDo – skal ikke utvide aktivt a11-scope:**

- **Arkade 5 sine Noark 5-tester:** Den kildekodeverifiserte katalogen over
  54 tester er dokumentert i `docs/ARKADE5-NOARK5-TESTS.md`. Gjennomgå
  import, faktisk kjøring, feil-/advarselsresultater, manglende dekning og
  sporbar kobling til DWM-kontroller og rapporter. Bevar forskjellen mellom
  Arkade-test, KDRS-jobb og normativ Noark-krav-ID.
- **Flertrådet/multiprosessor-kjøring:** Planlegg ressursstyrt parallellitet
  både per uttrekk, per operasjon og eventuelt per test; vurder CPU-bundet
  XPath/XML, I/O og eksterne prosesser separat. Krav om deterministiske
  resultater, kontrollert samtidighet, beskyttet Source, avbrytelse uten
  ødelagt kjøring, og isolering av resultatfiler/logg. Benchmark og test
  før standardoppsett endres. Ingen implementasjon i a11.

Se `docs/reference/noark5/NOARK5-CONTROL-TO-PRESERVATION-ROADMAP.md` for prosesskjeden
kontroll -> kvalitetssikring -> godkjenning -> bevaring.

## Operasjonssynlighet og modenhet

- Modenhet defineres per operasjon som `alpha`, `beta` eller `stable`.
- GUI bruker forståelige valg: `Alle (inkl. Alpha)`, `Beta og stabile`, `Kun stabile`.
- Workflow-raden bruker kompakt prefiks `(A)`, `(B)` eller `(S)` slik at én operasjon fortsatt vises på én rad.
- Generell operasjonsmetadata ligger under `config/`, ikke under `noark5_workflow/`.
- `config/operations.json` er generell policyfil.
- Ukjent/udefinert operasjon skal behandles konservativt som Alpha.

## Jobber og identitet

- Dagens `JOB-001`-ID-er er midlertidige tekniske ID-er.
- Senere modell skal skille intern ID, kort label (f.eks. `1525_001`) og full label (f.eks. `1525_001 Velferd (1998-2018)`).
- Aktiv jobb skal være tydelig i hovedvindu og Jobber-vindu.
- Samme source kan brukes i flere jobber.
- Forskjellige jobber i samme jobbliste skal ikke bruke samme output-root.
- Eksisterende jobber skal kunne redigeres og kjøres på nytt uten tap av tidligere historikk.
- Jobbens `operation_params` skal være autoritativ; mutable operasjonsobjekter må ikke lekke konfigurasjon mellom jobber.

## Jobblister, autosave og recovery

- `.n5jobs` er brukerens eksplisitte, varige jobblistefil.
- Implementer separat crash-safe autosave/recovery under app-workspace, som standard `<temp_dir>/joblists/recovery/`.
- Recovery skal ikke overskrive original `.n5jobs` automatisk.
- Recovery skal oppdateres ved relevante jobb-/workflow-endringer.
- Ved oppstart skal nyere recovery kunne oppdages og brukeren tilbys gjenoppretting eller forkasting.
- Recovery må knyttes til original jobbliste og ha tidspunkt/revisjonsinformasjon.
- Etter eksplisitt lagring skal tilhørende recovery kunne ryddes eller markeres håndtert.

## Workflow og kontrollpunkter

- Flere kontrollpunkter i samme workflow.
- Fortsett fra lagret execution cursor.
- Praktisk ende-til-ende-test av kontrollpunkt krever minst to reelle operasjoner i workflow.
- Senere: kjør valgte operasjoner, retry, pause/resume og mer avansert scheduler.

## Resultater, kjøringer og AIC

- Innfør gjennomgående run-ID per operasjonskjøring og resultatregister per jobb.
- Overordnet single-/batchkjøring har én egen run-logg per kjøring; samme format brukes for single og batch.
- Overordnet run-logg skal være sammendrag og referere til jobb/output, ikke duplisere detaljert operasjonslogg/PREMIS.
- Innfør eksplisitt output-policy per operasjon, f.eks. `unique`, `append`, `versioned`, `replace`, `fail`.
- Skill arbeidsresultater/testhistorikk fra det som finaliseres til AIC.
- Resultatregister skal gjøre det mulig å markere hvilke resultater som er kandidater for finalisering.
- Gjør AIC-finalisering til eksplisitt workflow-steg med manifest/subset-valg.
- PREMIS og andre historikkfiler skal ikke overskrives stille ved rerun. PREMIS-historikk skal bevares/akkumuleres.

## App-workspace, setup og huskede mapper

- `temp_dir` er rot for appens arbeidsområde, ikke én flat temp-katalog.
- Standardstruktur: `logs/runs/`, `setup/`, `joblists/`, `work/`, `cache/`.
- `run_log_dir`, `setup_dir` og `job_list_dir` kan overstyre standardplasseringene.
- Tom verdi / `Bruk standard` betyr fallback til undermappe under `temp_dir`.
- Skill konfigurert standardmappe fra `last_*`-verdier som bare betyr sist brukte dialoglokasjon.
- Standardiser huskede mapper: Noark source, DIAS output, METS-import, Legg til fil/mappe, setup og jobblister.
- Setup eksport/import bruker plattformuavhengig JSON-format.
- Reset skal gi dokumenterte standardinnstillinger.
- Profiler for arbeidsoppsett vurderes senere; huskede mapper er generell brukerkomfort og er ikke det samme som profiler.
- På sikt flyttes runtime-state og brukerinnstillinger til plattformriktig per-user application-data-område.

## Repositorystruktur

- Repo-root skal bare inneholde filer med klar root-rolle.
- Generell applogikk legges under `app/`.
- Generell konfigurasjon og policy legges under `config/`.
- `noark5_workflow/` skal bare brukes for Noark 5-spesifikk logikk.
- `settings.py` og `version.py` kan vurderes flyttet senere som en egen bevisst refaktorering, ikke midt i et funksjonelt fix-trinn.
- Midlertidige versjons-wrappere bør ryddes ved en kontrollert konsolidering; canonical runtime-filer foretrekkes.

## UI-konsistens

- Bruk knappereglene i `INTERFACE.md` konsekvent i nye dialoger.
- Gjennomgå resterende GUI ved senere UI-opprydding slik at primær, sekundær og stopp/fare har samme semantikk overalt.
- DIAS-dialog: rydd senere plassering av `Utdatamappe` / `Velg mappe…` / METS uten å prioritere kosmetisk ombygging foran funksjonelt arbeid.
- Workflow-listen skal fortsatt være kompakt med én rad per operasjon.

## Kjøremiljø og videre arkitektur

- Windows desktop er nåværende testede hovedmiljø.
- Test Windows RDS/Terminal Server før dette erklæres støttet.
- Headless worker/server på Windows/Linux er prioritert senere.
- `LocalExecutor` skal kunne suppleres med `RemoteExecutor`.
- Flerbruker følger samme klient/server-plan: utvid eksisterende
  `IdentityProvider` og transportnøytral `UserIdentity`, server validerer
  autentisert aktør og rettigheter. Klientens aktive bruker er ikke
  serverens tjenestekonto. Identiteten i kø/pågående jobb er frosset
  ved innsending; historikken beholdes. Se USER-04–07.
- Store kilder skal normalt refereres via delt lagring, ikke lastes opp til worker.
- Senere Linux/macOS-launchere og testmatrise ved behov.
- Docker/Podman er naturlig for backend/worker, ikke som erstatning for desktop-GUI.
