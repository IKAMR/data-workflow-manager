# Changelog

## v0.3.3-a3

- Direkte import av én til tre hovedmapper, rekursivt mappeinnhold og
  dra/slipp med atomisk kollisjonssperre; utvid/sammenfold og SIARD-roller i utkast.
- Rettet Qt-eiersøk ved overskygget window-metode, og vanlige vindusknapper.
- DBPTK-valideringsrapporter og organisert SWM-utvalg; eksplisitt DWM-mottaks-
  og overføringsevidens uten endring av originaler eller ny provenienspåstand.
- Ferdig SIP/AIC-innpakning avvises som payload. Windows/EPP-akseptanse åpen.

## v0.3.3-a2

- Felles redigerbar SIP-pakkeplan for selvstendig og eksplisitt valgt jobb:
  filer, rekursive mapper, tomme mapper, flytting, kildestatus og lokale utkast.
- Kontrollerbare SWM- og Work-dokumentasjonsforslag, SIARD-periodedata
  og separat ikke-muterende kontroll av ekstern ET/SWM AIC.
- Samme strenge EPP-produksjonsprofil; oppdatert logg-/provenienskontrakt.
  Native Windows, full test.bat og EPP-ingest gjenstår.

## v0.3.3-a1

- EPP-kompatibilitetsprofil basert på ET-Producer/SWM: komplette 16 pakkefelt,
  SIP/IP og AIC-relasjon, METS/PREMIS-inventar, originale XSD-er og EPP-logger.
- Ny eksplisitt selvstendig Qt-pakkejobb med tre mapper og METS-import.
  Eksisterende Noark 5-operasjon bruker samme motor; aktiv jobb endres ikke.
- Strømmer kildefiler til TAR, verifiserer faktisk TAR og metadata offline før
  publisering, sperrer filkollisjoner og avbrudd. EPP-ingest gjenstår.

## v0.3.2

- Samordnet individuell og gruppevis avviksvurdering med sporbar
  kildeidentitet, separat struktur-/depotstatus og redaksjonell tekstkorreksjon.
- Samlet uttrekksvurdering med ingress og hovedtekst; innholdsstyrt
  rapportbygger, depotprofiler, tekstressurser, dynamiske brevfelt,
  produksjons-/HIST-/SIARD-kontekst og frosset flerformatrapport med vedlegg.
- Kontekstbasert objekt-, XML-, M-ID-, dokument- og funninnsyn;
  rolle-/statusanalyse og eksplisitt delgruppevurdering.
- Separate arbeidsvinduer 5/6 og depotkladd, responsiv layout;
  lokal brukerprofil og datarot, portabel stasjonsbinding,
  Work-tilgang og robust rapportopprydding.

Se [releasenotater](docs/RELEASE-v0.3.2.md). Alpha-historikken nedenfor
beholdes for sporbarhet. Full sluttversjonstest må bestå før publisering.

## v0.3.2-a35

- Steg 6 åpnes som eget ikke-modalt vindu; steg 5 beholdes operativt
  på en annen skjerm. Jobb og Work er bundet, og modal dialog tilhører
  sin arbeidsflate. Gjenåpning beholder aktiv gjennomgang; periodeinnsyn
  fra steg 5 gjenbruker årsdiagram og periodeavstemming uten ny gjennomgang.
- XML-innsyn direkte fra steg 5/6 og eksisterende detaljviser: kombiner
  element, eksakt/delverdi, M-ID i valgt XSD-versjon og system-ID.
  Sidevis treffliste med eksakt struktur-node, lesbar avgrenset kontekst
  og originaltekst, også for XML på én linje. Kildedata er uendret.
- Kontekstanalyse av valgt funngruppe/enkeltfunn: knytt bare attestert
  objekt-ID til dokumentert XML-eier og arkivdel, vis registrerte
  saksroller, administrativ enhet, status, avskrivning, år og klasse.
  Skille manglende/flertydig/ikke koblet; kildeposter er ikke unike
  arkivobjekter. Ingen utledning av leder eller skyld.
- Velg delgruppe og bekreft felles merknad via eksisterende KS-editor,
  opp til 100 uvurderte direkte kildeposter per pulje. Behold tidligere
  vurderinger og redaksjonell historikk; ingen automatisk vurdering av
  Arkade-sammendrag. Avgrenset analyse til 1000 kildeposter med synlig grense.

## v0.3.2-a34

- Hovedtall i steg 6 åpner eksisterende spesialistvisninger for alle
  ni nivåer, med valgt arkivdel, paginering, metadata og kontekst.
  Eksakt rapportert arkivdel-ID/forekomstlinje avgrenser objektlisten.
- Fysiske dokumentfiler: sidevis liste på tvers av PUID, uten automatisk
  filutkopiering; entydig filkobling åpner dokumentobjektet. Objektvisning
  får XML-innsyn og verifisert dokumentkopi.
- Standardverdifunn grupperes per M-ID med separate referanseversjoner,
  verdier, antall og standardverdier. Deklarert versjon fremheves;
  tekniske detaljer i egen fane. Eksakte katalog-/XSD-feltforslag åpner
  forekomstlisten, derfra objektet og XML i kontekst.
- Dokumentindeks: fast linje for aktuell fil, blank når ingen, avkortet
  ved lange stier med full tooltip. Guidet vindusgeometri tilpasses
  polert layout og breddeavhengig minimum; behold fast footer i steg 6.

## v0.3.2-a33

- Funn og vurderinger: egne handlinger for redaksjonell retting av
  individuelle merknader og samlede merknader, skilt fra faglig revurdering.
  Én atomisk korreksjon per gruppe, med før/etter, redaktør og dato;
  de opprinnelige KS-hendelsene, status, ansvarlig og rapportvalg beholdes.
- Depotvurdering: «Lagre tekstkorreksjon» for ingress og hovedtekst
  (arkivdel: hovedtekst), med separat teksthistorikk. Ingen ny vurderings-ID
  eller endring av status, dato, ansvarlig, vedtak eller vilkår.
  Eksisterende og nye faglige vedtak bevarer korreksjonsloggen.
- Korrigert gjeldende tekst brukes i rapporter; eldre forhåndsvisning
  blir utdatert. Originale kontrollresultater og tidligere rapporter
  omskrives ikke. Sperr utdatert kladd og endret medlemskap.
- Rett tre a32-regresjonstester: rullbar depoteditor i justerbar splitter,
  eksakt forventet gjeldende vurdering ved lagring og selvstendig
  depoteditor fra steg 5/7 (ikke modal exec). Øvrige testkrav beholdes.

## v0.3.2-a32

- Frikoblet depotvurdering fra steg 5 og 7, med selvstendig kladd,
  gjenåpning av samme editor, kontroll av gjeldende vurdering og
  kildegrunnlag ved lagring; eiermodal faglig navigasjon.
- Trinn 6 Funn og vurderinger: rediger tidligere samlet merknad,
  med eksplisitt puljevalg, eksakt gjeldende medlemskap og historikk.
  Individuelt revurderte eller nye uvurderte funn endres ikke.
- Dobbeltklikk/Enter og kildeinnsyn: gruppemedlemsliste, rapportert
  XML-linje og system-ID, lagret DWM-test/Arkade-kontroll, PUID og
  eksisterende metadata-/forekomstvisning og M-ID-katalog.
- Oppsummeringsfunn for standardverdier viser lagrede sammenligninger,
  referanseversjon, ekstra verdier med antall og standardliste;
  Arkade-oppsummeringer viser lagrede unike kontrollområder.
  Manglende entydig evidens forklares uten ny kontroll.

## v0.3.2-a31

- Hovedvurdering for hele uttrekket: egen ingress og hovedtekst/begrunnelse,
  åpne tidligere lagret vurdering, behold tidligere beslutning og
  historikk; eksplisitt ny registrering ved lagring.
- Faglig rapport: uavhengig valg av ingress og plassering av hovedtekst
  øverst, senere eller helt utelatt (inkl. fagregister). Valgt status,
  formelle vilkår, tekniske kildeposter og utkastregler uendret. Frosset
  valg og avtrykk; ingress på førstesiden av faglig brev/sammendrag.
- Trinn 7: alltid synlig uttrekksstatus og direkte «Vis hovedvurdering»;
  eksakt arkivdelstatus, ny betegnelse Ingen sikker arkivdeltilordning.
  Innholdstilpass nedre kolonner, adaptiv panelbredde og manuell reset.
- Rapportvalg: automatisk kolonnebredde, tydelig sperreårsak og
  konfliktindikasjon; kort status «Akseptabelt avvik». Ved mulig
  beslutningskonflikt med valgt vurdering vises eksplisitt varsel, ikke
  nytt vedtak. Full Windows/Qt og reell rapportakseptanse gjenstår.

## v0.3.2-a30

- Trinn 6: fast topp, nivåmeny og bunnhandlinger; rulling avgrenset til
  faglige innholdspaneler. Bunnknapper brytes etter tilgjengelig bredde
  med samme navigasjonsroller. Beholder øvrige dialogers scroll-reserve.

## v0.3.2-a29

- Faglig brevforside med egne valgfrie leveransereferanser og faktisk
  mottaksdato, tydelig vurdering før omfang og vedleggsoversikt.
- Forslag fra valgt Work, frosset brevfeltavtrykk og konsistent
  HTML/PDF/DOCX; forbedret lesbarhet og faglig PDF-metadata.
- Sluttkontroll mot reelt lagret kontrollgrunnlag og manuelle
  godkjenningsbrev; gjenstående native og faglig akseptanse synliggjort.


## v0.3.2-a28

- Jobbspesifikk leveransekontekst: kildebase, migrering, relaterte
  Noark-/SIARD-uttrekk, dokumentversjoner og kildehenvisninger.
- R08/R09/R15 gjengir valgt kontekst i eksisterende rapportmotor og
  modulrekkefølge; nye dynamiske felt og frosset manifestbinding.
- Eksplisitt lagring og ny kontroll ved endret Work-revisjon. Ingen
  automatisk kobling, kontroll, filklassifisering eller sammenslåing.

## v0.3.2-a27

- Rapportbygger: tilpasset rekkefølge av eksisterende R-kapittelgrupper,
  faktisk HTML-/dokumentrekkefølge og tekstplassering ved tilhørende gruppe.
- Eksakte tekstrevisjoner og presentasjonsmal i depotvarianter og egne
  portable rapportprofiler. Behold standardomfang og jobbspesifikke valg.
- Fast kort sammendrags- og faglig brevutkastmal, samme faggrunnlag og
  vedlegg. Frosset oppsett og avtrykk i manifest, ingen nye depotvedtak.

## v0.3.2-a26

- Dynamiske rapportfelt fra effektive parametere, lagret Work og
  rapportidentitet; enkle deklarative vilkår med tydelig kilde og utfall.
- Rediger, bekreft eller utelat konkret forslag før generering. Frys
  kildeverdier, tekstrevisjon og bekreftelse; avvis endret grunnlag.
  Utelatte forslag lagrer kun avtrykk og status. Ingen nye vedtak.

## v0.3.2-a25

- Lokalt versjonert tekstressursregister i eksisterende portable
  profilformat: opprett, ny revisjon, importer/eksporter, velg
  konkrete statiske tekster og frys innhold/revisjon i rapportmanifest.
  Deklarerte dynamiske felt kan registreres, men ikke utfylles ennå.
- Enkel/Medium/Full beholdes med skjulte valgfrie LEGO-detaljer.
  Valgfri kort sammendragsforside i HTML/PDF/Word/ODT, etterfulgt
  av samme faglige grunnlag og vedlegg. Ingen nytt depotvedtak.

## v0.3.2-a24

- Felles vedleggsoversikt i faglig rapport, faktiske PDF-/Word-/ODT-filer,
  rapportforhåndsvisning og frosset manifest. Vis integrerte vedlegg
  og separate registre tydelig; eksisterende LEGO-valg beholdes.
- Kartlagt R01–R22 mot aktivt rapportgrunnlag og dokumentert målbilde,
  teksttyper, gjenbruk og trinnvis a25–a29-plan.

## v0.3.2-a23

- LibreOffice ODT: foretrekk Windows-konsollstarter, vent på stabilt og
  lesbart ODT-arkiv og kort på privat profillås.
- WinError 145, delingsbrudd og andre midlertidige låser ved opprydding
  skal ikke forkaste en ferdig rapport. Begrensede nye forsøk, lokal
  journal og automatisk bakgrunnsopprydding, også ved neste Qt-oppstart.
- Eksport flytter verifisert pakke atomisk før privat restmappe ryddes;
  opprydding er ikke rapportfeil. Behold reelle konverteringsfeil.

## v0.3.2-a22

- Obligatorisk registrering eller komplettering av eksisterende DWM-profil
  ved Qt-oppstart, før API, hovedvindu, jobblister og kjøring. Behold
  bruker-ID og per-Windows-bruker data; avbrudd gir ingen arbeidsflate.
- Verifiser lagret profil; ugyldig eksisterende profil erstattes ikke ved
  ny registrering. Atomisk profillagring.
- Flerbrukerstøtte og serveridentitet planlagt innenfor eksisterende
  frontend/backend-, API- og executorarkitektur.

## v0.3.2-a21

- r02: Normaliser rapportmål og testens midlertidige rot til samme
  kanoniske sti på Windows, også ved 8.3-navn. Behold lenke-,
  Source/Work/AIP-sperrene.

- Rapportkontekst fra importerte Work-leveransemetadata, lokal brukerprofil
  og valgt depotprofil. Brukerprofil med organisasjon og kortnavn.
  Kontroller depotavvik og bind metadatarevisjon til forhåndsvisning.
- Standard rapportmål `repository_operations/report` ved siden av DWM;
  eksisterende Source/Work/AIP- og publiseringssperrer videreført.
- Gjenbruk generell systembeskrivelse fra systemprofilregister; entydig
  ID/navn eller eksplisitt valgt profil per jobb. Lokal historie fra
  registrert innleveringsinformasjon, med kontroll før rapport.
- Felles eierrelativ plassering for alle modale Qt-dialoger; også bekreftelser,
  meldinger og filvalg. Separat størrelse i steg 6 og 7; flyttbart og
  skalerbart infofelt i steg 7 (høyre/nederst).

## v0.3.2-a20

- r02: Korrigerte Windows-uavhengig UTF-8-lesing i rapportregresjonen,
  A32-tellekontrakten i testen og A51-projeksjonens kompatibilitet
  med eksisterende rapportgrensesnitt.

- Ny innholdsbasert faglig rapport: ett rapportprodukt, én valgt
  rapportvariant og ett frosset manifest, uavhengig av hvem som leser det.
  Arkivskaper, arkiveier, arkivdepot og utførende rådgiver/tester erstatter
  mottaker som rapportkontekst.
- Enkel/Medium/Full og LEGO-modulene styrer samme faktiske rapportinnhold;
  hovedmoduler, detaljer, vedlegg A–D og fullstendig funnregister E.
  Én avkrysning for å ta med faglige vurderinger. Gamle utvalgsflagg
  tolkes som union ved ny rapport; eksisterende revisjoner beholdes.
- HTML alltid; PDF, DOCX og ODT i synlig separat formatfelt.
  Bare eksplisitt valgt ODT krever LibreOffice; manglende Writer
  hindrer ikke øvrige formater. E følger valgte dokumentformater.
- Depotprofiler lagrer nye varianter uten mottaker. Gamle varianter
  og eksporterte rapporter bevares; ved konflikt velges ikke en gammel
  variant automatisk. Eksplisitt kopiering i rapportbygger.
- Manifest, faglig revisjon, frosset forhåndsvisning og atomisk
  publisering beholdt. Historiske API-er for eldre pakker er ikke
  lenger den aktive rapportdialogens valg.

## v0.3.2-a19

- Husk verifisert stasjonsvalg for aktuell jobbliste, lokalt per bruker
  og klient. Bekreft for én åpning eller husk til senere; avbryt er standard.
- Ny verifikasjon av Work-UID, sti, kildetilgjengelighet og stasjonsvalg
  ved hver åpning. Endret identitet/kandidat krever ny bekreftelse;
  ingen automatisk mapping ved manglende eller tvetydig kandidat.
- Glem valget fra Eksisterende jobber. Atomisk lokal lagring, uten
  endring av historiske resultater, Source, ACL eller Windows-alias.
- Inkluderer a18 og a17-r02 fra sist bekreftet pushet a17.

## v0.3.2-a18

- Work-etterkontroll: tydelig grønn bekreftelse med før/etter-tall,
  antall historiske avvik som er lesbare, 0 aktive avvik og grønne
  hake-markerte statusceller. Historiske avvik blir ikke aktive feil.
- Rød/gul status ved restavvik, ufullstendig kontroll eller manglende
  positiv lesetest. Skiller godkjent administratoroperasjon, planstatus
  og bekreftet lesetilgang som ordinær bruker.
- Gjeninnført a17-r02 eierrelativ modalplassering fra tidligere delta;
  den var ikke med i bekreftet a17-commit.

## v0.3.2-a17

- Work-tilgang: behold opprinnelige avvik under undersøkelse, sperret
  plan og administratorforsøk. Egen tabell for observasjoner med
  reparasjonsgrunnlag og egen tabell for filsett, forslag og sperrer.
- Strukturerte sperrer med omfang og konkret feilobjekt; ikke reduser
  fire avvik til to anonyme feilmeldinger. Ingen endring av ACL ved sperre.
- Ordinær ny lesekontroll beholder tidligere rader i dialogøkten; skiller
  fortsatt avvik, bekreftet lesbar sti og ikke verifisert. Fravær fra
  ny avviksliste er ikke bevis for reparasjon.
- Den separate UAC-hjelperen viser samme ordinære observasjoner som
  lesende kontekst, med uendret avgrenset, eksplisitt reparasjonsplan.

## v0.3.2-a16

- Work-tilgang: sorterbar, skrivebeskyttet tabell med status, objekttype,
  navn og relativ sti; separat detaljfelt, norsk Lukk og ny lesekontroll.
- Reparasjonsplan viser foreslåtte objekter, sperrer og DACL-detaljer
  separat. Stabil raddata ved sortering, eksplisitt reparasjonsvalg,
  lokal layoutpreferanse og uendrede Source-/Work- og UAC-grenser.

## v0.3.2-a15

- Automatisk lesende tilgangskontroll av Work ved første åpning på
  klienten, flytting, gjenhenting og klargjøring; lett kontroll ved
  gjenåpning. Full kontroll ved forespørsel, med særskilt tilgangsfeil,
  fillås, manglende objekter og ufullstendig dekning.
- Eksplisitt reparasjon gjenbruker a14s DACL-backup og hash-kontroll;
  kjent A260-/avleveringssett eller én valgt utilgjengelig fil under Work.
  Ingen bred mappereparasjon, eierskifte, Source-endring eller omkjøring.
- Ved sannsynlig rettighetsfeil kan bruker be om Windows UAC for separat
  reparasjonsdialog med ny kontroll og bekreftelse. Appen forblir ordinær.
- Tilgangssjekk i eksisterende rapportarbeider før generering/eksport;
  norsk stasjonsbekreftelse. Native akseptanse gjenstår.

## v0.3.2-a14

- Ved åpning av v5-jobbliste på annen Windows-stasjon finner DWM den
  eksisterende Work-jobben via UID og samme relative sti. Etter bekreftelse
  brukes faktisk stasjon direkte, også når tidligere bokstav er opptatt.
  Ingen SUBST eller Windows-mapping; Source/Work vises med aktuell sti.
- Work-definisjonens registrerte stier og historiske evidensfiler beholdes;
  verifiserte jobblokasjoner oversettes ved lesing. Normal lagring beholder
  registrerte stier og registrerer brukte bokstaver, mens jobblisten bruker
  aktuell Work-referanse. XML, Siegfried/A29, objektindeks og rapportbinding
  gjenbruker lokasjonsoppslaget med øvrige integritetskontroller intakt.
- A260 og avleveringsvalidering bruker unik publiseringsstaging som på Windows
  arver godkjent Work-mappes tilgangsrettigheter. Ingen automatisk ACL-reset.
- Eksisterende jobber → Kontroller og reparer Work-tilgang: lesende ACL-diagnose
  for publiserte A260-/avleveringsfiler, eksplisitt bekreftelse av forelderarv,
  lokal DACL-sikkerhetskopi og SHA-256-verifisering uten omkjøring eller
  endret Source, teknisk eller faglig status. Native akseptanse gjenstår.

## v0.3.2-a13

- Én aktiv per-bruker datamappe: `%LOCALAPPDATA%/IKAMR/DataWorkflowManager`.
  Depot-, rapport-, system- og brukerprofiler, logoer, innstillinger,
  Qt-preferanser, standardtekster, lokale logger og registre gjenbrukes.
- Automatisk, journalført migrering av kjente tidligere datamapper.
  Originaler og konfliktverdier bevares under `_migration`; eksisterende
  aktiv verdi beholdes ved konflikt, navngitte profilvarianter kopieres.
- Åpne datamappe og vis migreringsstatus i Setup – Generelt. Testkjøring
  isoleres fra brukerens produksjonsdata.

## v0.3.2-a12

- Depotprofilen samler logoer, header, ingress, hovedmoduler, selvstendige
  vedlegg og dokumentformater for Enkel/Medium/Full per rapporttype.
- Låst Default, egne depotprofiler, portabel JSON med to logoer, rapportbygger
  med visuell eksempelvisning og vanlig frosset rapportforhåndsvisning.
- Status og valgt faglig vurdering holdes adskilt fra profilens terminologi.
  Valgfritt komplett vedlegg E også i redigerbare formater.
- Tydeligere samlevurderingsreferanser og fremhevet navigasjon til trinn 7.

## v0.3.2-a11

- Gjenbrukbare rapportprofiler: Kort, Middels, Full og egne varianter med
  modulvalg, dokumentformater og innebygd depotlogo; standard per rapporttype.
- Versjonert profilimport/eksport og lokal administrasjon av rapport- og
  systemprofiler. Direkte generering/eksport med samme frosne kontrollkjede.

## v0.3.2-a10

- Merknader/depot viser eksisterende verifisert KS-grunnlag, samlevurderinger,
  mottakervalg og restpunkter separat fra ordinære merknader og depotvedtak.
  Dobbeltklikk gir begrunnelse og kildeposter; ingen ny kontroll eller indeks.
- KS/depot: konklusjon foran hierarkisk HTML-innholdsoversikt, bedre sideflyt
  for registerreferanser, synlig ufullstendig systemprofil og norske dialogvalg.

## v0.3.2-a9

- r02: rettet standard test.bat-kall, norske statusetiketter med kildekode
  i parentes, og fjernet dupliserte datagrunnlagslenker i innholdslisten.

- KS/depot: delbare rapportparametere, finere detaljmoduler, nummerert navigasjon,
  avstemte arkivdelsummer, oppfølging separat fra informasjon og eksakte
  Arkade/DWM-samsvarsgrupper med referanser. Uendret frosset kildegrunnlag.
- Native GUI: initial tabelltilpasning, oppdaterte testkontrakter, eksplisitt
  lukking av SQLite og testdiagnostikk. `test.bat native` velger vanlig Python
  med PySide6; Windows-verifikasjon gjenstår.

## v0.3.2-a8

- a8: Valgfri redigerbar LibreOffice Writer-rapport (.odt) for KS/depot/intern pakke, identiske moduler og frosset filmanifest. Krever lokal LibreOffice Writer; ingen ny Python-avhengighet.

- Søkbare systemprofiler, komplett metadataoppslag, eldre profilkomplettering og valgfri lokal depotlogo i alle hovedformater.
- Modulvalg etter legoprinsippet, samlet arkivdelvolum, restpunkter med funnlenker og dokumentert forslag til videreføring av samlevurdering.
- Felles rapportidentitet, tydeligere beslutnings- og mottakerskille, PDF/Word-sideflyt, G-referanser og utvidet forhåndsvisning.
- Uendret frosset eksport, faglig historikk og mottakeravgrensning; utvidede syntetiske regresjoner.

## v0.3.2-a7

- Endelige SHA-256-delingsoversikter for begge mottakere, verifisert mot alle ferdige filer før eksport av intern pakke.
- Intern rapportstartside, tydelig mottakeroppsummering, tre headernivåer, dokument- og seksjonsnavigasjon og direkte PDF/Word-åpning.
- Stående hovedrapport, liggende vedlegg og kontrollerte sideskift; separate systemprofiler og lokal historikk, varsel i depoteditor.
- Hovedoppsummering av formatstatus, separate faglige registreringer/kildeposter og kildeavgrenset dokumentinventar.

## v0.3.2-a6

- Felles rapportidentitet og lesbar hovedstruktur for KS og depot, samlet HTML-navigasjon.
- PDF-innholdsfortegnelse foran faginnholdet, vektede kolonner og diagramforklaring; E refererer til fellesmerknader uten å endre funnregisteret.
- Word med redigerbare diagrammer og innebygde data, kolonnebredder og bedre tabellflyt.
- Full verifisert PUID-statistikk, separat fysisk A210-inventar og kildebevisst periodeoversikt; ukjent forblir ukjent.
- Eksplisitt lokalt gjenbruk av systembeskrivelse, uendret mottakeravgrensning og frosset eksport.

## v0.3.2-a5

- Faglig hovedvurdering, mottaker, systembeskrivelse, statistikk og A–D-vedlegg i begge mottakerrapporter.
- Separate kildetall og objektforekomster, eksplisitt dokumentert linjesamsvar og varsel ved mulig beslutningskonflikt.
- PDF med bokmerker, innholdsfortegnelse og valgfrie enkeltfunn; Word med sidetall, redigerbare tabeller og innholdsfortegnelse. Ingen duplisert hovedbegrunnelse.

## v0.3.2-a4

- r02: Oppdater eldre dialogregresjon til justerbar vertikal splitter uten fast maksimalhøyde.

- Samordnet avvik i entydig arkivdel, gjenstående kildepost og direkte fellesmerknad.
- Filtrering, strukturrekkefølge, justerbart detaljfelt og forbedret dialogfokus.
- Lesbart depotgrunnlag med arkivdeloppslag; status og begrunnelse i hovedrapport.
- Rapportvalg med faglige avviksmerknader, HTML-vedlegg øverst, valgfrie samlede
  PDF/Word-filer, lesbar forhåndsvisning og tydelig eksport.

Endringslogg for Data Workflow Manager (DWM), tidligere Noark 5 Workflow Manager.
Nyeste versjon først. Ordinære releaser beskriver samlede endringer siden forrige release; alpha-oppføringer beskriver utviklingstrinn.

Kildegrunnlag: Git-historikken på `dev-0.2.7-alpha` til og med `29aa0ccedf` (a37), eksisterende [versjonshistorikk](docs/RELEASES.md) og a38-delta. Historiske oppføringer er sammendrag av dokumenterte commits, ikke en fullstendig revisjon av hver kodeendring. Manglende alpha-numre er ikke konstruert. Commitmeldinger med tvetydige versjonsnumre er omtalt separat nedenfor.

Tillegg a39–a53: oppføringene bygger på verifisert Git-historikk på `dev-0.2.7-alpha` til og med `a8c85ab59a5475eeeff65983b12bd2be0a083691` og dokumenterte endringer i de respektive inkrementene. Se [konsolidert backlog](docs/plans/DWM-BACKLOG-CONSOLIDATED.md) og [GUI-ToDo](docs/plans/GUI-TODO.md) for status og gjenstående arbeid.

## v0.3.2-a3

- r02: Rettet Windows-avhengig tegnkoding i regresjonstesten for
  samlet avviksvurdering. UTF-8 ved lesing av HTML og JSONL;
  rapportproduksjon og programversjon uendret.

- Arkivdelens deklarerte start/slutt, opprettetDato, avsluttetDato og
  arkivdelstatus vises separat fra observerte år og faglig periodevurdering
  i trinn 5–7 og rapportgrunnlag. Manglende/utydelig grunnlag gir ingen
  arvet periode. Rapporten viser vurderte år kun for valgt, verifisert fagpost.
- Inkluderer a2 i samme leveranse; ingen endring i hovedvindunavigasjon.

## v0.3.2-a2

- «Vurdert – ingen merknad» for eksplisitt nivå og egnede, direkte
  kildebundne beskrivende målerader. Velg uvurderte mål i egen dialog.
  Atomisk lagring i eksisterende strukturregister; ingen arv, KS-endring,
  automatisk godkjenning eller depotvedtak. Historikk og rapportvalg beholdes.

## v0.3.2-a1

- r04: Samlet og individuell KS-vurdering, struktur, merknader og
  tilsvarende fagdialoger bruker felles eierforankret vinduspolicy:
  dra størrelse, maksimer manuelt, gjenbruk normal størrelse per rolle/skjerm,
  justerbare innholdsfelt i KS/struktur, norske handlinger. Ingen endring
  av vurderingslogikk eller navigasjon mellom hovedtrinn.

- r03: Workshop viste fortsatt dobbeltføring i r02. Samordning på
  faglig temanivå i verifisert heluttrekks-KS, også eldre inline-evidens,
  uavhengig av individuelle arkivdel-/linjereferanser. Ingen avledning
  av objektidentitet. Antall objekter fra DWM (19), Arkade som kilde,
  én bekreftet handling for begge. Ulike verdier/antall separate.

- r02: Lesbare vurderingstemaer, kravforklaring, separate kontrollfunntall
  og tydelig handling. Samordner M052/N5.15, M053/N5.22 og M054/N5.25
  ved samsvarende kildegrunnlag, verdi og antall i heluttrekket.
  Én eksplisitt vurdering og rapportmerknad, to bevarte kildeutfall;
  ingen påstått objektidentitet ved aggregert evidens.

- Samlet faglig vurdering av uvurderte funn i en bekreftet gruppe,
  hele uttrekket eller valgt arkivdel; maks. 100 per pulje, tidligere
  vurderinger beholdes. Eksisterende A13-historikk og fagstatuser.
- Felles merknad i mottakerens HTML-rapport med sporbare detaljrader;
  gruppe-ID i CSV/JSONL. Teknisk status og depotvedtak uendret.
- Prioritert v0.3.2-roadmap etter workshop; native akseptanse åpen.

## v0.3.1

- Sammenhengende depotarbeidsflyt i trinn 5–7: uttrekksoversikt,
  struktur-/avviksvei, samlet faglig vurdering og gjenopptak.
- Interaktive fagpaneler, dynamisk layout, årsdiagrammer og adaptive
  søyler med eksakt omfang og lagret kildegrunnlag.
- Kildebundne vurderinger, merknader, historikk, periode-/journalavstemming
  og depotbeslutninger; skalerbar Arkade-/KS-behandling.
- Dokumentregister og referanseavstemming, PUID MIN/MAX, behovsstyrt
  klargjøring og uavhengig A270/A280-status.
- Integrert mottakeravgrenset depotrapport med vurderinger og vedlegg A–D;
  forbedret Windows-/Qt-stabilitet. Ingen automatisk godkjenning.
- Se [releasenotat](docs/RELEASE-v0.3.1.md); alpha-historikken beholdes nedenfor.
  Full sluttversjonstest og praktisk akseptanse kreves før tag/publisering.

## v0.3.1-a36

- r02: Fordel kategoriene over hele tilgjengelig diagramflate; adaptive
  søylebredder (smale ved tett innhold, bredere ved god plass). Merknader/depot
  åpner som status/tabell og har uavhengig visningsvalg. KS uten verifiserte
  tall vises som forklarende tekst, aldri som en «Ukjent»-søyle.

- Trinn 5: smalere vertikale søyler og kategoriavstand etter panelbredde;
  full etikett når mulig, etablerte forkortelser, vertikale etiketter når
  høyden tillater det, ellers avkorting. Kompakte tall og presise hoverdata.
  Uavhengige skalaer, orientering, tabell og kombinasjon beholdt.
- Nytt valgbart panel Merknader og depotvurderinger. Gjeldende A32-merknader
  og A24-depot-/periodestatus per eksakt omfang, også fordelingen av
  arkivdelvedtak. Direkte merknad, felles depotvurderingsdialog,
  opprinnelig merknadshistorikk og inngang til trinn 7. KS-tall vises som
  et datert A33-øyeblikksbilde etter eksplisitt åpning, ikke ved passiv
  indeksbygging. Samme rapportbundne registre og rapportprosess.
- Native Windows-akseptanse og full test.bat gjenstår.

## v0.3.1-a35

- r03: Selvstendige søyle-/stolpediagrammer i trinn 5, automatisk
  retning etter disponibel panelgeometri og lokalt lagret ikonvalg
  Auto/Vertikal/Horisontal. Arkivdeler med fire stablede objektnivåer,
  samme farger som årsdiagrammet. Tabell og kombinert beholdt.

- r02: Tre globale og tre lokale visningsikon (tabell, diagram,
  kombinert), horisontale stolper med separate målingsskalaer, målefilter
  og kompakt stablet PUID-alternativ for avstemt helhetsinventar.
  Ny Avskrivning og Noark-verdilister; alle 17 historiske metadata-ID-er
  vises, 15 har eksisterende A130-fordelingsfelter. Presedensstatus og
  elektronisk signatur verifisert markeres uten lagret fordeling.
  M500/M502 med dersom lagret. Farge viser referanse/semantikk, ikke
  godkjenning. Ingen ny analyse. Native akseptanse gjenstår.


- Trinn 5: ni direkte innholdsvalg uavhengig av de fire layoutikonene.
  Seks ekstra fagpaneler, lokal lagring av innholdsvalg og skillelinjer,
  felles omfangsvelger også når arkivdeltabellen er skjult.
- Gjenbruker eksakt A250, autoritative SHA-bundne A130-målinger og lagret
  Siegfried-statistikk. Manglende eller tvetydige arkivdelverdier vises
  som ukjent; ingen ny analyse, indeksbygging eller faglig godkjenning.
- Tabellvisning skjuler diagrammet; valg av årsfordeling fra denne
  visningen går til Balansert. PUID per arkivdel fortsatt i eksisterende
  dokument-/formatvisning. Native Windows-akseptanse gjenstår.

## v0.3.1-a34

- r06: Mapper og dokumentbeskrivelser i arkivdeltabellen; alle fire
  objektnivåer i valgt arkivdels detaljtekst. Lagrede A250-tall gjenbrukes.

- r05: Kompakt topp i maksimert trinn 4 og MAX på trinn 5;
  eksisterende uttrekksvelger flyttes midlertidig til fast verktøylinje
  med Setup og Avansert modus. Lagre synlig ved ulagret/feilet lagring.

- r04: Fire direkte layoutikonknapper, tydelig valgt preset, årsdiagram
  øverst i egen layout, lesbar minimumsbredde i arkivdelprioritert layout,
  proporsjonale pikselstørrelser og Qt-innholdstilpasning av tabellkolonner.

- r03: Fire panelpresets, fokusvisning, kompakt topp, justerbare skillelinjer
  med lagrede proporsjoner, arkivdelfilter og horisontalt stablet årsdiagram.
  Korrigert Qt-kolonnefit med aktive geometrisignaler.

- r02: Innholdsbasert førstevisning av kolonner, kompakt årsdiagram under
  begge tabeller og avgrenset rulleområde; navigasjonsrad utenfor.

- Ordinær kjøring uten A270/A280 åpner ikke automatisk indeksressursvindu;
  eksakt kjøresnapshot og obligatorisk førkontroll beholdes.
- Trinn 5: grafiske nøkkeltall, lesbare kolonner, integrert stablet eller
  gruppert årsdiagram med fire valgbare objektnivåer og arkivdelomfang.
  Delgrunnlag og rest utenfor lagret årsserie er eksplisitt.
- Skiller lagret A250-kontrollutfall fra teknisk kjøringsfullføring;
  deklarert periode merkes med metadatakilde, ikke endret.

## v0.3.1-a33

- Indeksstatus åpner med lagret, historisk status eller eksplisitt
  ukjent status. Automatisk full indeksverifisering ved åpning er
  fjernet; eksplisitt oppdatering og nødvendige brukskontroller beholdes.
- Innsyn klargjør dokumentgrunnlag først ved fulltekstsøk eller
  eksplisitt oppdatering med dokumentinnhold valgt.
- A270/A280-paneler med statusfarger, behandling, tekstdekning,
  gjenstående, proporsjonal dekningsstolpe og sammenfoldbare detaljer.
  Fullført indeks med ekstraksjonsfeil skilles fra ufullført kjøring.
- Direkte filtrert visning av dokumentekstraksjonsfeil med eksisterende
  dokumentdekning og videre klargjøring. Ingen automatisk omkjøring.

## v0.3.1-a32

- Større KS-funngrupper kan avklares i bekreftede puljer på inntil
  100 hittil uvurderte, direkte arkivdelbundne funn. Viser valgt omfang,
  kilde/revisjon, funn-ID-er og gjenstående antall før lagring.
- Felles begrunnelse registreres fortsatt som individuelle A13-hendelser
  med egne mottakervalg. Ingen masseaksept eller automatisk endring
  av tidligere vurderinger.
- Felles Work-skrivelås, atomisk hendelsespublisering og kontrollert
  stopp mellom lagringer. Bekreftet delresultat og ny forhåndsvisning
  ved fortsettelse; uendret rapport- og beslutningsmodell.

## v0.3.1-a31

- Journaler og sammenheng i begge faglige arbeidsveier: I01/C16,
  H01–H07 og I02 med separate kildeutfall, antall, årsserier,
  eksakte datospenn og kildehash. Sammenligning er beskrivende,
  ikke normativ ekvivalens. Manglende/feilet kilde er ikke null.
- Arkades N5.59/N5.60 beholdes separat med rapporterte feiltall,
  status og avgrenset visning av originale resultatmeldinger.
- Periodematrisen utvides med faktisk lagrede datofelt på
  arkiv-, arkivdel-, mappe-, registrerings- og dokumentbeskrivelsesnivå.
  Årsgrunnlag og deklarerte perioder beholdes separat. Ingen
  omberegning, ny kontroll eller endring av lagret vurdering.

## v0.3.1-a30

- Årsdiagrammene i Analyse, Resultatvisninger og faglig gjennomgang
  har fast tegnforklaring, Y-akse og rutenett ved horisontal rulling
  av år/søyler. Aksebredden følger tall og skriftstørrelse.
- Serievelgere og visningsvalg kan brytes over flere rader.
  Separate årsserier, faste seriefarger, tabeller og kildegrunnlag
  beholdes; ingen ny kontroll eller endring av rapportdata.

## v0.3.1-a29

- Trinn 5–7 i Enkel modus bruker aktuell eier/skjerm og normal
  standardgeometri, med 1600 logiske px / 90 % som standardramme.
  Manuell maksimering beholdes som mulighet; retur til trinn 1–4
  gjenoppretter foregående geometri og tilstand.
- Innholdstilpassede og justerbare tabeller i trinn 5 og 7,
  med synlige tall, sortering og lokal geometrilagring.
- Avgrenset geometriediagnostikk også ved negative skjermkoordinater.
  Ingen endring av faglig grunnlag, rapporter eller vurderingsregler.

## v0.3.1-a28

- r02: Robust atomisk lagring av depotmetadata ved midlertidig Windows-fillås.

- Avviksorientert gjennomgang fra uttrekksoversikt med valgt arkivdel
  eller hele uttrekket, rapportbundne hovedtall og års-/periodevisning.
- Direkte dokumentreferanser, PUID og funn uten sikker arkivdel;
  retur til samme gruppe og omfang. Strukturveien og ekspertinngangene beholdes.
- Sjekkliste/METS fra trinn 6 og 7, samme vurderingshistorikk og
  mottakervalg, ingen automatisk godkjenning eller krav om 100 % sjekkliste.

## v0.3.1-a27

- Felles Work-verifisering av A29 i nivå 0/8/9, referansedetaljer,
  objektinnsyn og PUID. Eksakt A210, rapport, XML, run, SHA og omfang;
  skiller manglende, eldre og uverifiserbare registre.
- Direkte referansetellinger og kategorifilter, fysisk inventar og
  Arkades dokumentkontroller som separate kilder uavhengig av KS.
- A265 gjenbruker verifisert Work-register; ufullstendig XML-avstemming
  publiseres ikke som valgt register. Historisk planstatus adskilt
  fra aktuell registerverifisering.

## v0.3.1-a26

- Komplett, kildebundet Arkade-funnregister i kanonisk KS via eksisterende
  A8/A12, uten 300-grense for verifisert import. A220-forhåndsvisning
  kan ikke publiseres som komplett. Sidevis filtrering, vurdering og rapport.
- Bevarer historiske funnnøkler; identiske gjentatte kildefunn får egne
  forekomstbundne nøkler. Nye Arkade-vurderinger binder også kilde-SHA.
- Strømmende lesing av store Arkade-testtabeller og filhash. Faglig
  rapportvalg forklarer at tilleggene ikke er hele rapporten.

## v0.3.1-a25

- r02: Normaliser Work-stien ved faglig kildeoppslag (Windows 8.3/alias),
  og bruk eksisterende avgrenset atomisk retry ved publisering av
  AIP-kandidat. Ingen overskriving av tidligere kandidat.

- Faglig rapportvalg foreslår alle verifiserte, valgbare vurderinger til
  depot; arkivskaper og eksisterende KS-/sjekklistevalg forblir eksplisitte.
- Faktisk rapportoversikt viser valgte vurderinger og begrunnelse direkte,
  depotstatus og arkivdelsstatus adskilt fra teknisk status, samt utvalg,
  sperrer og sjekklistestatus. Vedlegg A–D fra eksakt rapportgrunnlag med
  lagrede tellinger, årsdiagrammer, perioder og lenker til komplette funn.
- A23 fryser de samme mottakeravgrensede filene; manifest og revisjon
  kontrolleres før eksport. Eldre materialisert HTML skiller depotvurdering
  og teknisk status. Jobblisterapporten merkes som teknisk/periodisk oversikt.
- Oppdatert referanseblob for renset sjekklistemal uten å endre
  sjekkpunkter, katalogidentitet eller historikk.

## v0.3.1-a24

- Personvern: renset skjult metadata og intern kobling i Word-referanser,
  syntetiske stieksempler, anonymisering av lokale brukernavn i
  publiserte testrapporter og presisert publiseringspolicy. Historiske
  testutfall og Word-innhold beholdt; ingen endring av Git-historikk.

- r02: Gjenopprettet lesing av rapportbundet, eldre uversjonert
  depotvurderingshistorikk uten eksplisitt vurderings-ID. Gjeldende
  vurdering må samsvare med siste historikkpost. Versjonerte registre
  og rapportkatalogen beholder kravet om eksplisitt ID; ingen migrering.

- Felles kildebundet depot- og periodestatus i uttrekksoversikt,
  faglig gjennomgang, samlet vurdering og Analyse; delvis status ved
  utilgjengelig KS. Oppfriskning etter lagring og retur fra spesialist.
- Perioderegister følger faktisk Work, også egendefinert undermappe;
  unik eldre plassering gjenbrukes, doble registre sperres. Eksakt
  arkivdel- og run-binding, historikk og begrunnelse bevares.
- Avansert viser uverifiserbar historikk særskilt og full begrunnelse.
  Komplett rapport og praktisk akseptanse gjenstår (QA-09 / QA-08).

## v0.3.1-a23

- PUID i trinn 5/6: verifiser eksisterende A29 i Work mot valgt A210 før
  eventuell klargjøring. Statistikk alene er eksplisitt merket, MIN/MAX
  og registerfunksjoner sperres, konkret årsak vises. Manglende register
  gir valg om klargjøring; ingen ny Arkade/Siegfried-kontroll.
- Periode og årsfordeling: direkte inngang fra trinn 5, eksisterende
  stolpediagrammer og ny start/slutt-avstemming i trinn 6, periodestatus
  i trinn 7. Hele uttrekket, hver entydig arkivdel og fem separate
  datofelt, eksisterende periodeeditor og A33-status. Årsgranularitet,
  ingen automatisk godkjenning. Native akseptanse gjenstår.

## v0.3.1-a22

- Trinn 7: eksplisitt hele-uttrekket- og uavklart-omfang, ni temaer,
  restpunkter, lagret konklusjon og rapportinngang.
- Uten sikker arkivdel: åpne eksakt A33-populasjon i eksisterende KS
  med låst omfang og verifisert indeks; kun kildeidentifiserte
  enkeltfunn kan vurderes. Arkivdelvedtak og rapport forblir sperret.
- Behold restpunkt ved retur og oppdater faglig status fra eksisterende
  registre. Native akseptanse og full test.bat gjenstår.

## v0.3.1-a21

- r02: Praktisk GUI-tilbakemelding: Utforsk objekter, Dokumentreferanser
  og Analyse er ordinære snarveier; trinn 7 i strukturveiens footer er
  også ordinær snarvei. PUID, MIN/MAX, Forrige/Neste og hovedretur har
  navigasjonsfarge.
- r02: Objektutforsker beholder eksakt inngangsnivå etter innlasting;
  globalt objektnivåbytte 1–8 uavhengig av tomme klasser, atomisk
  nullstilling av filter ved drilldown og retur til globalt utvalg.
  Tomt resultat forklares mot rapportert antall der tilgjengelig.
  Eksplisitt ny objektindeks i Work med bekreftelse, ellers gjenbruk.
  Ingen endring av XML-tolkning, vurderingsmodell eller testgrunnlag.

- PUID, dokumentreferanser og sentrale spesialist-/returknapper i trinn 5–7
  bruker samme navigasjonsfarge i aktiv profil.
- Trinn 7 viser eksplisitt retur til faglig gjennomgang eller uttrekksoversikt
  etter faktisk inngang; retur fra restpunkt tilbake til trinn 7. Ingen
  endring av lagring, kontroll eller lukking under innlasting.
- Syntetisk ende-til-ende-regresjon for struktur, KS-status, depotvurdering
  og frosset rapport. Siste planlagte alpha; native akseptanse før release.

## v0.3.1-a20

- Samlet faglig vurdering viser nivå-, målerad- og objektvurderinger
  separat fra KS, med åpne og sperrede restpunkter.
- Eksisterende rapportvalg, frosset forhåndsvisning og eksport inkluderer
  aktuelle strukturvurderinger med kilde, status og begrunnelse per mottaker.
  Historikk beholdes; endret eller manglende grunnlag sperres.
- Tydeligere hovedhandlinger og navigasjonsknapper i produksjonslinjen,
  struktur-/avviksvei, spesialistvinduer og rapportprosess.
- r02: Forrige/Neste bruker samme profiltilpassede navigasjonsfarge,
  inkludert nivånavn, Fortsett, side-/treffbytte og retur. Skoggrønn
  profil beholder blått. Lagre og neste forblir en egen lagringshandling.
  Valgt trinn fremheves uten ekstra bredde fra fet skrift.

## v0.3.1-a19

- Direkte faglig vurdering av nivå og entydig kildebundne målerader i
  strukturveien, med egen statuskolonne, begrunnelse, historikk og Lagre/neste.
- Objekt-/egenskapsvurdering gjenbruker samme statusvalg og historikk;
  tidligere merknader beholdes. KS-funn vurderes fortsatt i eksisterende
  KS-register. Ingen ny kontroll eller automatisk depotgodkjenning.
- Referanseobservasjoner kan vurderes mot verifisert A29-indeks.
  Rapportintegrasjon og native akseptanse gjenstår i a20/sluttport.

## v0.3.1-a18

- Ny strukturstart på 0. Oversikt; Fortsett uendret. Dokumentfil går
  videre til samlet faglig vurdering. Dobbeltklikk aktivt nivå åpner
  eksisterende spesialist, dobbeltklikk målerad viser tilgjengelig evidens.
- Nivåoversikter: bredere kolonner, datointervall og antall, avgrensede
  andeler, færre dubletter, arkivdelopplysninger, PUID-fordeling og
  forklaring av forskjellige referansetellinger. Full måleliste beholdes.
- PUID MIN/MAX: formatversjon, PNG/GIF som bildegruppe, tydelig skille
  mellom uidentifiserte, identifikasjonsfeil og flertydige.
- Rettet strømmetelling av XPath not(text()) (C20); ny kjøring gir
  korrigert resultat, historisk evidens beholdes og må avstemmes.
- Roadmap: a19 direkte strukturvurdering, a20 samlet rapport,
  praktisk akseptanse og releaseport gjenstår.

## v0.3.1-a17

- Trinn 7: kompakt statusoversikt med valgfri full A33-tabell, separat
  KS-opptelling og tydelig depotstatus. Dobbeltklikk velger oversikt.
- Filtrert eller bortfalt omfang retargetes aldri automatisk. Eksakt
  omfang verifiseres også ved lagring; ved avbrutt/feilet oppdatering
  fjernes gamle statusverdier. Lukking av trinn 7 avventer arbeiderens
  ferdigsignal uten blokkerende venting på GUI-tråden. Dokumentreferanser har egen inngang;
  sperrede registreringer og sjekkliste åpnes med egne filtre.
- Periode og antall: kompakte serievalg, sum også i diagrammodus og
  kildeverktøytips. MP-08: regresjon og praktisk akseptansematrise;
  native Windows-test og releaseport gjenstår.

## v0.3.1-a16

- Trinn 7 Samlet faglig vurdering fra produksjonslinjen og gjennomgangen:
  eksisterende A33-status, restpunkter, eksakt Work/rapport og valgt omfang.
- Direkte tilbake til KS-funn, periodegrunnlag og lagrede registreringer;
  eksplisitt depotvurdering og eksisterende frosset rapportprosess for hele uttrekket.
- Periode og antall: årsfordeling og sum registrerte år per datofelt,
  diagram, tabell eller begge, valg av serier og adskilt deklarert periode.
  Manglende år er ukjent, ikke null. Ingen ny test eller automatisk beslutning.
- Native Windows-akseptanse og visuell tilpasning mot målbildet gjenstår.

## v0.3.1-a15

- Faglig gjennomgang: egne lesende faner Periode og år og Journaler og
  sammenheng på tvers av Noark-nivå, i valgt uttrekk eller arkivdel.
- Oppgitte perioder fra leveransemetadata, arkivuttrekk.xml og arkivdel
  holdes adskilt fra observerte årsserier. Dokumentobjekt bruker
  forelders dato; endringslogg inngår ikke i arkivperioden.
- Løpende/offentlig journal, journaltyper, avskrivning, dokumentflyt,
  skjerming, gradering og endringslogg gjenbruker eksisterende A46-rader.
  Kilde, SHA og hull vises uten normativ godkjenning. Journalfiler og
  endringslogg overføres ikke til arkivdel.
- Direkte Analyse (år / bevaring og skjerming), samt kontrollmatrise
  for alle nivåer i valgt omfang. Native Windows-akseptanse gjenstår.

## v0.3.1-a14

- Avviksveien: kildegrad, treff/total per funngruppe og separate faglige
  statusantall. Egen prioritert rekkefølge, valgfri automatisk videre etter
  bekreftet lagring og avgrenset gruppeavklaring i eksisterende KS-historikk.
- Faglig fremdrift teller ferdig vurderte funn, avklaringer og nye funn
  separat fra kravdekning. Analyse har direkte KS-inngang; retur leser
  oppdatert grunnlag uten ny kontroll.
- Fortsett viser sist lagrede rapportbundne posisjon der kjent, med
  ny verifisering ved åpning. Neste starter fortsatt på Arkiv.
- Gruppebehandling begrenset til 1–20 nye, direkte arkivdelbundne funn
  og status Krever avklaring; individuelt bekreftede lagringer, ingen
  automatisk aksept. Praktisk Windows-akseptanse gjenstår.

## v0.3.1-a13

- Fast strukturmeny 0–9, synkronisert nivåvalg og Forrige/Neste;
  nivåtilpasset Helhetsoversikt med bevart full måleverdiliste og evidens.
- Direkte inngang til eksisterende tematisk Analyse fra trinn 5 og begge
  arbeidsveier i trinn 6; entydig omfang og retur til samme gjennomgang.
- Enter støtter radaktivering i uttrekksoversikten. Ingen ny kontroll ved
  åpning; praktisk Windows-akseptanse gjenstår.

## v0.3.1-a12

- Dobbeltklikk i Uttrekksoversikt åpner valgt Noark-nivå eller PUID.
  Enkeltklikk, omfang, ny start og eksplisitt Fortsett beholdes.
- Revidert roadmap, masterplanens målkontrakt, syntetiske målbilder og
  akseptansepunkter for konsolidering av Analyse, begge faglige arbeidsveier
  og samlet vurdering. Native Windows-akseptanse gjenstår.

## v0.3.1-a11

- Neste og trinn 6 starter på Arkiv for hele uttrekket; eget valg
  «Fortsett faglig gjennomgang» gjenopptar sist lagrede posisjon.

- Ett logisk spesialistvalg per nivå i faglig gjennomgang: Dokumentreferanser
  på Dokumentobjekt, eksisterende PUID MIN/MAX på Dokumentfil.
- Retur til samme gjennomgang uten unødvendig oppdatering ved ren lesing.
- Samme lagrede A210-filantall i samlet oversikt og Dokumentfil.
- Første PUID-gruppelesing i worker; ryddet fremdrift, maksimering,
  splitter og avslutningslivsløp. Ingen ny kontroll ved visning.

## v0.3.1-a10

- Rettet gjenbruk ved Windows-kortstier/frakoblet Source; bevarer
  SHA-verifisering av rågrunnlag ved registergjenbruk.

- Planlagt A265 etter A260 i nye DWM-profiler med Siegfried: klargjør eller
  gjenbruk eksisterende A29-dokumentregister og referanseavstemming.
- Eksakt A210-kildevalg, kontroll av manifest/kildehash og register,
  konservativ plasskontroll, fasevis fremdrift og avbrudd.
- Trinn 4 viser lagret A265-kjørestatus; trinn 6 gjenbruker PUID MIN/MAX
  og dokumentreferanser, med forklaring når A210 mangler.
- Eldre jobblister og KS beholdes; ingen ny test ved selektiv klargjøring.
  A270/A280 forblir valgfrie. Oppdatert roadmap, EW-backlog og kodekart.

## v0.3.1-a9

- Dokumentreferanser åpner lagrede Arkade Noark-kontroller (N5.28/30/32/33/34)
  først; rapportert status, feilantall og delresultater med kildebinding.
  Manglende eller uverifisert resultat er ikke null feil.
- Gjenbruker A29-referansevinduet med min/maks, flyttbar detaljdeling og egen
  fane for referanseobservasjoner; klargjøring kun ved eksplisitt valg.
- PUID MIN/MAX gjenbrukes; lagret Siegfried-statistikk vises mens eksisterende
  register verifiseres. Ved manglende register kan det klargjøres særskilt
  med aktivitet, tidsbruk og avbrudd; ingen ny Noark- eller Siegfried-test.
- Støtte for DWM-normalisert Arkade-rapporttype i A18 og avgrensede
  resultatopptellinger fra også store rapporter. Tidligere avslutningsrettelser beholdes.

- Dokumentasjon: gjeldende roadmap, EW-backlog, kodekart og varig
  etterarbeidskontrakt for planlagt a10–a12. Ingen ny kjørefunksjonalitet.

## v0.3.1-a8

- r04: Gjenbruk av eksisterende PUID MIN/MAX i trinn 6, med eksakt
  KS-profilfunn, status og begrunnelse i samme vurderingsregister.
  Frakobler konsollbro og kjøreplanleggerens Qt-filter før teardown;
  varig regel om kartlegging og gjenbruk før ny utvikling.

- r03: Normaliserer Work-stien i strømlesingstesten som i produksjon,
  slik at Windows-stialiaser ikke gir falsk evidensfeil.

- r02: Strukturorientert innhold og metadata direkte i trinn 6, separat
  funnfane, tydeligere krav-/testoversikt og strømlesing av store Arkade-kilder.

- Versjonsbundet krav-/XSD-referanse og separat lagret testutfall i trinn 6.
- Objekt- og egenskapsvurdering med status, kommentar, filter og neste.
- Eksplisitt kontroll av direkte XML-forekomster og valgt dokumentfils
  størrelse/hash samt eksakt lagret A29-formatobservasjon.
- Oppdatert roadmap/backlog a9–a10; ingen automatisk depotgodkjenning.

## v0.3.1-a7

- r04: Skalerbart avslutningsvarsel og Applogg med flyttbar splitter;
  eksplisitt frakobling av Qt-presentasjonsfiltre ved avslutning.

- r03: Avgrenset retry ved Windows-lås også i A32-rapportstaging og
  A23-publisering av forhåndsvisning; ny kontroll av grunnlag og avbrudd.

- r02: Lokal avslutningsdiagnostikk i Applogg, kvitterbart oppstartsvarsel
  og sikring av Qt-konsollbro ved widget-opprydding.

- Dokumentkjede i faglig gjennomgang med dokumentbeskrivelse, dokumentobjekt
  og fysisk dokumentinventar; eksplisitt omfang og manglende grunnlag.
- Direkte A29-referansestatus, kategoritall og detaljer, inklusive absolutte
  filstier og manglende inventarmatch; gjenbruk av eksisterende KS-merknader.
- PUID-tabell med format, versjon, filobservasjoner, valgt profil og
  fagstatus; direkte navigasjon til eksisterende KS-vurdering.
- Skiller fravær av lagrede funn, filter uten treff og ufullstendig dekning.
  Revidert roadmap/backlog a8–a10. Ingen ny normativ kontrollregel.

## v0.3.1-a6

- r04: Faglig gjennomgang bruker separat funnnavigasjon uten å overskygge
  native QWidget.move; vindusplassering kan igjen bruke Qt-metoden.

- r03: Korrigert regresjonstest for avbrudd ved normalisert Windows-målsti.

- r02: Avgrenset retry ved Windows-lås under atomisk rapportpublisering;
  ingen overskriving av eksisterende rapporter.

- Trinn 6 Faglig gjennomgang fra uttrekksoversikt, med struktur- og
  avviksorientert inngang, prioriterte funngrupper og sidevis detaljlesing.
- Felles eksisterende KS-vurdering, kildestatus adskilt fra fagstatus,
  filter, rekkefølge og lagret gjennomgangsposisjon per revisjon.
- Revidert masterplan a6–a10; ingen ny Noark-kontrollmotor eller ny
  vurderingsdatabase. Windows-klientakseptanse gjenstår.

## v0.3.1-a5

- Uttrekksoversikt i nytt trinn 5 i Enkel modus: identitet, arkivstruktur,
  arkivdeler, lagret dokumentinventar og størrelse.
- r02: Trinn 4 viser teknisk kontrollstatus; trinn 5 åpner uttrekksoversikt
  direkte og samler faglige innganger. Finn flere uttrekk i Source; ikke
  under kjøring. Kjøredetaljer i trinn 3, Funnvurdering i faglig arbeidsvei.
- r02: Aktiv KS projiserer verifisert Arkade PRONOM-statistikk mot valgt
  datert Nasjonalarkivet-profil, med separate historiske RAF-observasjoner,
  kildesporbarhet, sideindeks og KS-rapport. Ikke ny normativ kontroll.
- r03: Atomisk periodevurdering med avgrenset retry ved Windows-filås.
- r04: Innfelt, responsiv uttrekksoversikt i trinn 5, maksimering første
  gang, ingen tom returside eller dobbel spesialistmeny. Jobbskifte avbryter
  gammel innlasting; underordnede visninger returnerer til samme oversikt.
- r05: Separat vindusminne for trinn 5, gjenopprettet ordinær geometri
  på alle utganger og Lukk uttrekksoversikt tilbake til trinn 4.
- Avansert modus og historiske spesialistvisninger beholdes.
- Masterplan og a6–a10 oppdatert. Klientakseptanse og bredere profildekning
  gjenstår.

## v0.3.1-a4

- Kildebundne Arkade- og DWM-funn rutes til faglige hovedområder; per-nivå
  tellere og sidefiltrering, A29-observasjoner separat, uentydige funn i Oversikt.
- Direkte vurdering av eksisterende KS-funn med original funnnøkkel og
  kontekst; kildeutfall, operativ observasjon og faglig status holdes adskilt.
- Roadmap og backlog prioritert for a5–a10.

## v0.3.1-a3

- A29: objektnære referanseobservasjoner for hardkodede/absolutte, manglende,
  ubrukbare og ikke-matchende dokumentfilreferanser. Gjentatt bruk skilles
  fra avvik. Synlig i Oversikt, Dokumentobjekt og Dokumentfil.
- Sidevis detaljvisning i valgt omfang med XML-kontekst og registrering av
  manuelle KS-funn via eksisterende brukerprofil og avviksregister.
- Eldre dokumentregistre beholdes; detaljene klargjøres eksplisitt fra
  verifisert XML og lagret inventar, uten ny Siegfried/A280.

## v0.3.1-a2

- Synlig «Åpne jobbliste…» i felles overskrift for alle fire trinn i
  Enkel modus, med eksisterende åpnerute og kjøringsvern.
- A280: avgrenset retry for isolerte tilgangs-/delingsfeil ved dokumentlesing,
  transaksjonell feilstatus og forsøkshistorikk; øvrige dokumenter fortsetter.
  Gjentatte feil, endret grunnlag, utilgjengelig Source og skrive-/SQLite-feil
  stopper sikkert. Eksplisitt nytt forsøk via dokumentstatus, uten ny
  indeksering av vellykkede filer.
- Kumulativ fremdrift med feil og gjenstående; gjennomgått inventar med
  utelatelser skilles fra tekstdekning. Native Windows-akseptanse gjenstår.

## v0.3.1-a1

- Stabil A280-binding for standardpolicy ved status, preflight og fortsettelse.
  Eksakt eldre kontrollpunkt beholdes og verifiseres; reelle avvik sperrer
  automatisk nybygging. Tydelig separat kjøremarkør og SQLite-dekning.

## v0.3.0

- Samlet release av a1–a35: faglig validering, PUID-klassifisering og
  verifisert filkopi, Work-gjenbruk, ressurs- og indeksarbeid, GUI,
  kontekstlogg/Applogg og rapportering.
- Ren app- og distribusjonsversjon uten alpha-suffiks. Tidligere
  alpha-historikk og utestående akseptanse beholdes. Se
  [releasenotatene](docs/RELEASE-v0.3.0.md) for testgrunnlag og releasekrav.

## v0.3.0-a35

- Testretting: avgrenset atomisk retry for Siegfried-kontrollfiler og
  eldre katalogpublisering samt depotkommentarer. Behold kontrollpunkt,
  tidligere resultat og rapportbundet kommentarregister ved feil.

- Rett kollisjon mellom hovedvinduets referanse og Qt-metoden window()
  ved åpning av indekskvitteringer; behold eierkjede og tydelig radvalg.
- Lokal Applogg med korrelert feilstack, versjoner, fasetider og
  råhendelsesvisning. Skjermet standardeksport og eksplisitt forhåndsvisning.
  A270/A280-verifikasjon og kontrollpunkt beholdes; Windows-akseptanse gjenstår.

## v0.3.0-a34

- Testretting: evidensoversiktens eksplisitte overskriving bruker avgrenset
  atomisk publiseringsretry ved Windows-lås. Beskyttede mål kontrolleres
  på nytt før hvert forsøk; eksklusiv opprettelse beholdes.

- Testretting: PUID-kopiering bruker avgrenset atomisk publiseringsretry
  ved kortvarig Windows-lås, med avbruddskontroll og uten overskriving.
- Indekskvitteringer gir synlig klikk-, sperre- og feilrespons også ved
  manglende modul, prosessoppstart eller protokollfeil. Korrelert lokal logg
  med fase og tekniske feilkoder; tidligere godkjent preflight beholdes.
- Direkte **Applogg** fra hovedvindu og indeks-/lesevindu uten Work-oppslag.
  Behold Kontekstlogg og lokal loggmappe. Native Windows-akseptanse gjenstår.

## v0.3.0-a33

- Isoler historisk A270-kvitteringslesing i avbrytbar leserprosess med
  avgrenset Work-binding, lesefaser og nøytral stillstandsindikator.
  Behold preflight og full integritetskontroll før bruk/kjøring.
- Test A280-kontrollpunkt ved avbrudd/rollback/fortsettelse. Avgrenset
  Windows-retry og avbruddssjekk ved første SQLite-publisering.
  Praktisk Windows/SMB-test og ytelsesmåling gjenstår.

## v0.3.0-a32

- Testretting: A260 bruker avgrenset atomisk publiseringsretry ved
  kortvarig Windows-lås, uten overskriving av tidligere eksport.
  Indeksvinduer beholder den native Qt-metoden done og håndterer
  brukeravbrudd via reject/closeEvent.

- Egen eid, avbrytbar arbeider for A280/A270-forhåndskontroll i indeksvinduet.
  Lesing, anslag og kjøring har synlige faser, lokal starttid, medgått tid,
  arbeidersignaler og faktisk målbar fremdrift. Ukjent total vises eksplisitt.
- Ved avbrudd/lukking avventes faktisk arbeideravslutning uten blokkerende
  venting på GUI-tråden. Radvalg og detaljer beholdes under kontroll.
- Gjenåpning viser tidligere status som historisk; full verifisering kreves
  ved eksplisitt kontroll/bruk/kjøring. Ingen ny indeks ved ren statuslesing.
  Reduser unødvendig dobbel preflight-inventering; behold ny uavhengig
  revalidering før kjøring og opprinnelige SHA-256/SQLite-krav.
- A270 Metadatasøk og A280 Dokumentfulltekst, direkte skrivebeskyttet Innsyn,
  tekniske detaljer og separat preflight-anslag. Lokal eksport av avgrenset
  fase-/tidsdiagnostikk også før det finnes en kjørekvittering.
- Syntetiske regresjonstester for A280 alene, avbrudd, feil, uendret
  Work/Source, historisk status og vinduslivssyklus. Praktisk Windows/SMB-
  akseptanse og måling av I/O-flaskehals gjenstår.

## v0.3.0-a31

- Testretting: eldre A55-integrasjonstest simulerer nå lesende
  indeksstatus og kontrollerer uavhengighet mellom A270, A280 og jobber
  uten å kjøre forhåndskontroll. Produksjonskode er uendret.

- Indeksstatus leses automatisk uten kjørevalg. Kontroller gjeldende
  rapport, objektindeks, rot-XML-fingeravtrykk, indeksmanifest, SQLite og
  tabelltall. Vis A270 og A280 separat, gjenstående arbeid, dekning og
  historikk. Manglende A280 utløser ingen dokumentinventering.
- Skill faktisk jobb-/Source-/Work-/plan-/policyendring fra autosave,
  radvalg og progresjon. Behold obligatorisk forhåndskontroll og
  rapportbundet skrivevern; ingen utilsiktet ny indeksjobb.
- Livssyklusvern for utsatte Qt-tabelltilpasninger, slettede headere og
  ikke-modale dialoger. Avbryt lesing sikkert før lukking; gammel
  statuscallback skal ikke oppdatere ny dialog.
- Fortsettelsesdialog viser resterende deljobber og historisk total.
  Aktiv A270 vises som pågående; tidligere feil beholdes som historikk.
- Lokal, eksplisitt eksport av tillatte tekniske A270-kvitteringsfelt
  med forhåndsvisning. Ingen overskriving eller automatisk oversending.

## v0.3.0-a30

- Testretting: behold faktisk stavemåte av rot-XML-filnavn i
  oppstartsmeldingen; kontroller avbrudd også rett etter fremdriftsmeldinger.

- A270: fjern vilkårlig samlet tak på 20 millioner metadatafelt; behold
  sikkerhetsgrenser for enkeltverdier, stier, dybde og sikker XML-parser.
  Avgrenset SQLite-cache, batchvis transaksjon i privat staging og
  integritetskontroll før publisering. Leser og objektindeks har samme
  tekniske radkapasitet.
- Presis grense-/fasediagnostikk, separat indeksstatus ved teknisk
  gjennomført kontrollplan, målt rate uten ukjent ETA, og fortsettelse
  av lagret plan fra neste deljobb uten ny ordinær kontroll.
- Lokal, eksplisitt tillattfeltsbasert teknisk JSON-eksport fra A270-kvittering
  uten arkivinnhold. Ingen automatisk oversending. GUI-eksport følger a31.

## v0.3.0-a29

- Testretting r02: normaliser opprinnelig metadatafil til samme faktiske
  sti ved verifisering (Windows kort-/langsti), behold SHA-256 og
  registreringsidentitet. Uavhengig mappeidentitet før dokumentinventaret
  forbruker ikke inventarets signaturmålinger. Robust testflytting med
  avgrenset retry av midlertidig Windows-lås; reelle endringer avvises.

- Lagringsvalget før ressursvurdering hindrer falsk «Source endret»-stopp
  ved første jobblistelagring. Eksakte endringer og ny vurdering ved behov;
  obligatorisk preflight beholdes.
- Verifiser avgrenset ressursgrunnlag fremfor rotmappetidsstempel alene.
  Behold valgt Work, verifiser lagret metadatautkast og tydeliggjør
  indeksvalg/antall deljobber ved start i Enkel modus.

## v0.3.0-a28

- Enkel, steg 2: «Finn Work-forslag» viser aktiv mappestrukturprofil.
  Bytt profil for valgt Source uten å endre Setup. Ved manglende treff
  forklarer DWM årsaken og foreslår profil, stikontroll eller manuelt valg.

## v0.3.0-a27

- Manifesttestene sammenligner faktisk målmappe og filnavn, slik at
  ulike skrivemåter av samme midlertidige Windows-mappe utløser testlåsen.

- Ressursanslag: verifiser faktiske mappe- og filnavn i tillegg til
  stat-signaturer, også i tidligere tomme mapper.
- Atomisk publisering av loggmetadata og rapportcache: avgrenset retry
  ved WinError 5/32/33; ingen overskriving av eksisterende rapportcache.
  Jobbliste og lagringsrotmanifest kontrollerer målfilens revisjon på nytt
  før hvert forsøk og stopper ved endring under ventetiden.
  Regresjonstester med reell backoff og trygg flytting av testmapper,
  også ved rotomkobling. Batch-regresjon følger a27s Work-registrering.

- Enkel kjøring: felles valgt-jobb-policy for Continue og ordinær kontroll;
  batchknappen har én synlighetsansvarlig. Fontavhengige stabile knappespor,
  idempotente statusoppdateringer og ingen gjentatt layoutveksling mellom
  A15/A39/A40. Praktisk Windows-/DPI-akseptanse gjenstår.
- Finn flere: neste ledige aNN per uttrekk, individuelt Work-valg, profilbasert
  Source inkludert content/_work, eksplisitt valg ved tvetydig Source.
  Gjenbruk med verifisert Work-UID/Source og eksisterende kontrollpunkt;
  konflikter per rad, ingen automatisk kontroll eller overskriving.
- Ny batchjobb får lagret DIAS LABEL som jobbnavn. Eldre avvik kan korrigeres
  eksplisitt fra gjeldende Work-metadata uten å flytte Work.
- Ressursplanlegging viser målt CPU/RAM og ledig Source-/Work-kapasitet i
  bakgrunnsundersøkelsen (YT-01 delvis). Benchmark, adaptive beregninger,
  profiler, scratch og parallellitet beholdes som restarbeid.

## v0.3.0-a26

- Testretting r02: isolert Lagre som-regresjon får os og korrekt Qt-flagg;
  tester både native Windows-dialog og øvrige plattformer. Produksjonskode uendret.

- Testretting r01: behold eksplisitt gjenopprettingsvei for ukjent Work;
  ubundet kildeevidens går samme sikre vei. Eldre regresjonstester beholdes.

- Stabiliserer knappestatus i Enkel/Avansert, LABEL ved jobbregistrering,
  norsk Work-bekreftelse og forklarende deljobb-/ressursvisning.
- Profilbasert Work-valg med avgrenset bakgrunnslesing, lagret status,
  neste ledige mappe og eksplisitt, identitetsbundet gjenbruk av påbegynt
  registrering. Eldre, ubundet kildeevidens og kontrollresultater bevares.
- Deaktiverer automatisk filsystemovervåking i resultatnettleseren; eksplisitt
  oppdatering. Native nettverks-/Qt-akseptanse gjenstår.
- Mottakslogg: faktisk ekstern SHA-256-verifikasjon og dokumentert import
  av tidligere operasjoner. Ingen automatisk karantenefrigivelse;
  sikker dekryptering/utpakking og antivirusmotor gjenstår.

## v0.3.0-a25

- Fysisk arbeidsområde adskilt fra DWM Work, registrering av eksisterende
  områder, eksplisitt mål og rolle/profil.
- Frosset SHA-256-manifest, selektiv overføring med Python/Robocopy,
  plasskontroll, ingen overskriving, failover og nytt verifisert forsøk.
- Separate forsøkslogger, manifest, PREMIS og valgfri jobbtilknyttet historikk;
  antivirus og bevaringsgodkjenning forblir separate.

## v0.3.0-a24

- Lokalt volum- og leveranseregister med eksplisitt identitetsbekreftelse,
  portabel katalog, historisk filinventar og valgfri SHA-256; behold a14-stasjonsmapping.
- Global SIARD-lik A−/A+/A0 og Ctrl-snarveier i Qt, husket per bruker.
  Native Windows/Qt-akseptanse og bred praktisk portabilitet gjenstår.

## v0.3.0-a23

- Testretting r01: sammenlign faktisk mappeidentitet ved Windows-kortsti, og behold opprinnelig tjenestekall ved ordinær depotvurdering. Formell beslutning bruker eget eksplisitt kall.

- Trinnvis KS-rapportprosess med mottakeravgrenset utkast, sidevis full forhåndsvisning, hashkontroll og eksport av identiske filer; separat intern evidenspakke.
- Arkiveiers spørsmål/svar/bekreftelser med kontakt, dato og journalreferanse i eksisterende merknadsregister; formell depotbeslutning med myndighet, vilkår og historikk i eksisterende vurderingsregister.
- Valgbar rapportheader, eksplisitt depotnavn, husket rapportmål, lesbare statuser og arkivdelnavn. Ingen automatisk deling, beslutning eller journalføring. Utvidet METS-profil og praktisk akseptanse gjenstår.

## v0.3.0-a22

- Faglig inngangsoversikt i felles valideringsflate, fra Enkel, Avansert og Analyse, med ni nivåer, rapportidentitet, arkivdeler, separate periodegrunnlag, faglig fremdrift og anbefalt handling.
- Veiledet KS: eksakt arkivdel- og avklaringsfilter i eksisterende sideindeks, bevaring av ulagret vurdering ved filterbytte, rullbart vurderingsfelt og ny innlasting etter KS.
- Ingen ny vurderingsdatabase, statusarv eller normativ godkjenning. Felles samlingskoblinger, forekomstinspeksjon og generell GUI-akseptanse videreføres som åpne der de ikke er verifisert.

- Testretting r01: lukk SQLite-testforbindelsen eksplisitt etter transaksjonen; kontroller at testdatabasen kan slettes på Windows.

## v0.3.0-a21

- Faglig kontrolldekning per valgt kjøring med hashbundet individuell evidens, eksplisitt ukjent/utelatt/avbrutt/feilet, adskilt kontrollutfall og vurdering.
- Versjonert, skrivebeskyttet observasjonsprojeksjon over eksisterende kanonisk v1, egne DWM-/Arkade-/eksterne kilder og katalogreferanser uten dobbelttelling.
- Proveniens for 15 Noark-XSD-er, tre ADDML-eksempler og KDRS Standard/U1/U2; separat XSD- og verdiregistervisning, avgrenset XSD- og motor-QA. Full Saxon-paritet og normativ kravdekning er fortsatt åpne.

## v0.3.0-a20

- Felles skrivebeskyttet filinnsyn fra dokumenttreff, dokumentdekning, resultater, kontekstlogg og kopihistorikk; verifisert lokal kopi før ekstern åpning.
- Dekning per jobb og jobbutvalg, filtrert CSV over alle sider og eksplisitt nytt forsøk for valgte tekstutelatelser med bevart forsøkshistorikk.
- Arkivdel-/nivåfilter i felles søk og direkte/overordnet merknadshistorikk med synlig koblingsgrense.

## v0.3.0-a19

- Rask og full ressursundersøkelse, gjenbruk per jobb og fase, restanslag ved fortsettelse og tydelig ukjent total.
- Tre startmåter for separat indeksarbeid med obligatorisk forhåndskontroll. Ved automatisk eller direkte start kan uavhengige jobber fortsette etter sperre.
- Sist observerte indeksstatus lagres lokalt. Work-kvittering og kjørelogg sammenholder anslag med faktisk tidsbruk og indeksstørrelse. Se [indeksarkitekturen](docs/architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md).
- Testretting r01. Den isolerte a56-testen bruker pakkekontekst og a19-statusdata og kontrollerer rapport, revisjon og endret policy for valgt rad.

## v0.3.0-a18

- Ikke-modal kontekstlogg per jobbliste, jobb, kjøring og deljobb med UID-korrelasjon, fritekstsøk, kildefilter, lokaltid og rå UTC. Gjenbruk Work-kjørelogg, deljobbhistorikk og tidligere PUID-kopihistorikk; åpne detaljlogg, mappe, manifest og feilliste, eller eksporter valgte sammendrag og én rålogg.
- Separat lokal klientdiagnostikk for tidlige feil, faktiske API-/GUI-feil og ubehandlede Python-unntak; avgrensede nye sesjonssegmenter, ingen endring i PREMIS eller Source. Nytt forsøk fra Kopihistorikk med samme register for ordinære PUID/UNKNOWN.
- Unike midlertidige jobblistefiler, flush/fsync før publisering, kontroll av endring under lagring og eksplisitt separat recovery-kopi. Ingen automatisk overskriving av recovery-kandidat. Dette er ikke en distribuert lås.
- Regresjonstester og oppdatert loggkontrakt/backlog. Samlet Windows-/nettverksakseptanse, full loggdekning og generell loggkuratering gjenstår.

## v0.3.0-a17

- Felles ikke-modal indeks-/ressurskjede for startplan, manuell undersøkelse, separat indeksklargjøring, søk og fremdrift; én aktiv kjede og sperret konkurrerende oppstart.
- Innholdstilpasset Kopihistorikk og ressurs-/indekstabeller med husket manuell bredde, fullverdi-tooltip og reset; tom feilliste deaktiveres.
- Oppdatert GUI-prinsipp, dokumentasjon og native Qt-/retry-regresjon; eldre a61-rutetester tilpasset ikke-modal vindushjelper uten krav om Qt. Helhetlig Windows-/flerjobbakseptanse gjenstår.

## v0.3.0-a16

- Tre ressurs-/startmodi, ikke-modal startplan og tydelig A270/A280-status.
- Source-diagnostikk og profilbasert, kildebeskyttet dokumentkopimål.
- Kopihistorikk med logg/feilliste og nytt forsøk bare på feilede filer.
- Adaptiv MAX-layout, konsolidert dokumentasjon og regresjonstester.
- Praktisk Windows-/Qt-test og full testpakke gjenstår.

## v0.3.0-a15

- PUID-kopiering: vedvarende operasjonslogg i output, filvis feilhåndtering og ett nytt forsøk på feilede filer etter første passering.
- Delvis fullført og ingen kopierte filer vises eksplisitt; bare verifiserte kopier registreres i manifest og Work-historikk. Original evidens og integritetskontroller beholdes.
- Felles kontekstlogg for øvrige operasjoner følges opp separat. Praktisk Windows-test gjenstår.

## v0.3.0-a14

- Klientlokal Windows-alias for tidligere stasjonsbokstav til samme tilgjengelige disk/nettverksdeling, uten omskriving av Source, Work eller evidens. Ingen erstatning av opptatt stasjon.
- Felles inngang «Eksisterende jobber» i Enkel/Avansert: koble til tidligere stasjon og hente en eksisterende jobb fra Work inn i aktiv jobbliste med samme UID og kontrollstatus, uten ny kontroll.
- Personlig øktmapping er ikke en generell flytting av Work. Praktisk Windows- og flerklienttest gjenstår.

## v0.3.0-a13

- Direkte manuell tilordning av eksisterende PRONOM-ID til opprinnelig UNKNOWN, med begrunnelse, katalogproveniens og historikk.
- Original og supplert formatopptelling i PUID-vinduet, med separat til-/fra-telling og tilgang til supplerende filutvalg.
- Eksplisitt bruk av publiserte DAKM-masterkoblinger fra eksakt lokal registeridentitet og versjon til felles fil-ID. Ingen endring av originalfiler eller Siegfried-evidens.
- Praktisk a12-observasjon av navigasjon og kopifremdrift; videre GUI- og DAKM-akseptanse beholdes.

## v0.3.0-a12

- Modusavhengig navigasjonsknapp mellom PUID-grupper og enkeltfiler; kopifremdrift øverst med fase, tellere og medgått tid.
- Applikasjonsnøytralt formatregister: lokale tmp-ID-er, lesing av felles fil-ID-er fra DAKM, manuell klassifisering og gjenbrukbare regler for opprinnelig UNKNOWN, separat Work-historikk og kopiering av supplerende grupper.
- Eksport av lokalt definisjonsforslag; masterimport og direkte manuell tildeling av offisiell PRONOM-PUID gjenstår. Original Siegfried-evidens beholdes.
- Dokumentasjon av praktisk gjennomgang, faglige kontrakter og utestående akseptanse. A12-delta levert, full Windows-test og praktisk verifisering gjenstår.

## v0.3.0-a11

- Kopifremdrift med faktiske tellere, medgått tid, SHA-256-verifikasjon og historikkregistrering. Levert delta og praktisk operatørobservasjon; ikke verifisert i gjennomgått fjernhistorikk.

## v0.3.0-a10

- Foreslå uttrekksnær outputmappe ved filutkopiering, etter kilde- og målbeskyttelse og eksplisitt valg.

## v0.3.0-a9

- Fjern redundant inngang til PUID-oversikten i Analyse.

## v0.3.0-a8

- Forbedret Analyse, PUID-kategorisering (bl.a. HTML), kolonnebredder, MIN/MAX, indeksstatus og oppstartsstatus.

## v0.3.0-a7

- Utvidet kjørestatus og tilgang til full kjørelogg, ressursdialog og plassering av popupvinduer.

## v0.3.0-a6

- Batchimport med utsatt DIAS-metadataimport og kjøreprofil med 19 deljobber.

## v0.3.0-a5

- Forbedret PUID-layout, MIN/MAX, filnavigasjon, varsling ved UNKNOWN-avvik og release-kompatible regresjonstester.

## v0.3.0-a4

- Gjeninnført PUID-oversikt og filutkopiering fra v0.2.8, rettet UNKNOWN-visning og GUI.

## v0.3.0-a3

- Rettet indeksstart og utvidet visningsinnstillinger.

## v0.3.0-a2

- Utvidet valideringsoversikt, KS-gruppering og kildegrunnlag.

## v0.3.0-a1

- Faglig valideringsflate med helhetsoversikt og filtre.

Kildegrunnlag for a1–a10: commitmeldinger på `dev-0.3.0-alpha` til og med
`b1e6f1a88`; a11/a12 bygger på leverte deltaer og praktiske observasjoner,
ikke verifisert fjerncommit. Se [konsolidert backlog](docs/plans/DWM-BACKLOG-CONSOLIDATED.md).

## v0.2.7-a64

- Felles live-status: skill tid siden siste kjøremelding/livstegn fra tid siden siste målbare fremdrift; første måling er utgangspunkt. Vis aktiv deljobbtid, eksakte dokument-/filtellere og kjente A270-tellere med ukjent total. Ikke tolk stillhet eller livstegn som prosessdiagnose; 100 % filbehandling er ikke avsluttet kontroll.
- A280: begrens publiserte live-oppdateringer til om lag fire per sekund, med umiddelbar første måling, milepæl og sluttstatus. Kjøreloggen får faktiske, innholdsfrie tellere ved første måling, adaptive intervaller (100/1 000/5 000/10 000 filer), minst etter 60 s når ny fremdrift foreligger, og ved siste avvikende teller. Ingen logg per fil.
- Resttidsanslag for filbehandling baseres på økning fra første teller i denne økten, ikke gjenbrukte filer; vis ukjent målegrunnlag, endret omfang og avsluttende kontroll. Etterarbeid kan bruke samme øktanslag i strukturerte statusmeldinger. Ingen endring av Source, indeksrevisjon, varige kontrollpunkter, arbeidsflyt eller Noark-regler.
- GUI-048 delvis implementert; praktisk Windows-verifikasjon gjenstår. GUI-049–051 registrerer uavhengig skrivebeskyttet jobbvisning under kjøring, korrekt vindustittel ved jobbskifte og fullstendig merket ressursanslag ved fortsettelse.

## v0.2.7-a63

- Work: avgrensede nye forsøk ved Windows-feilkode 5, 32 og 33 for atomisk utskifting og lesing av JSON. Behold siste gyldige fil ved vedvarende feil; ingen sletting av gammel jobbstatus som reservehandling.
- Uendret jobbdefinisjon skrives ikke om ved hvert kontrollpunkt. Publisering av jobblisteindeksen etter en deljobb skriver ikke om andre jobbers Work-status.
- Ved permanent lagringsfeil stoppes kjøringen; behold siste verifiserte autoritative kjøremarkør og skill teknisk deljobbresultat fra lagret fullføring. Sperr automatisk fortsettelse ved usikkert kontrollpunkt. Ved oppstart beholdes eksisterende Work-/resume-kontrakt.
- Enkel modus: oppdater uttrekksvelger og lagringsknapper når kjøringslåsen endres, også etter feil/avbrudd. Kjøringsdetaljer viser gjeldende jobbstatus separat fra historisk teknisk utfall.
- Praktisk Windows-test med midlertidig fillås og gjenopptakelse gjenstår. Ingen endring av indeksmodell, Noark-regler eller Source.

## v0.2.7-a62

- Rettelse i dokumentinventaret før A280: gjenbruk én kontrollert Source-sti, håndter fysisk verifiserte Windows-stialiaser og skill mellom lenke, sti utenfor Source, endret fysisk mappeidentitet og ustabil stat-signatur.
- Tidlig inventar kontrollerer en mappe på nytt ved avvikende stat-signatur. Bare identisk barneliste og uendrede filsignaturer med verifisert mappeidentitet gir et ferskt anslag; endrede/ukjente grunnlag sperres. Slike ustabile observasjoner kan ikke gjenbrukes som manuell dokumentundersøkelse.
- Behold eksplisitt dokumentomfang, avbrudd, oppføringsgrenser, A270-resultat og rapportbundet kontroll før faktisk A280. Ingen endring av filfingeravtrykk, indeksmodell, lagrede kjøreplaner eller Source. Native Windows og det konkrete volumet må retestes.

## v0.2.7-a61

- Avansert modus: synlig Lagre som i eksisterende verktøylinje, uavhengig jobbmerking for flerjobbredigering og direkte inngang til felles kjøreplanlegger. Merk viste og Fjern merking endrer ikke aktiv jobb, kjøreplan eller startutvalg. Merkede, skjulte rader angis eksplisitt; ny/åpnet jobbliste og Lagre som nullstiller lokal merking.
- Kolonnemeny med lokale visningspreferanser og standardoppsett. Eksisterende logiske kolonner, sortering/filtrering og dragbare paneler beholdes. Planlagt A270/A280 vises som standard; status- og ressurskolonnene kan vises via menyen.
- Aktiv jobb: lagrede hovedkontroller, direkte valg av Siegfried, Arkade og A270/A280 for nye jobber gjennom felles avhengighets- og historikkvern; DWM-rapportkjeden endres via profil. Ressursanslag, siste undersøkelse, indeksstatus og direkte inngang til avbrytbar inventering og etterarbeid. Ingen skjult inventar-I/O på GUI-oppfriskning.
- Ingen endring i ordinær enkelt-/flerjobbstart, a59s ressursdialog, sikkerhet, jobblisteformat, Source eller Work. Praktisk Windows/Qt-akseptanse gjenstår (GUI-003/012/031/032, NAV-01–08/51).

## v0.2.7-a60

- Kompakt Enkel modus: redusert felles topp-/navigasjonsluft, bedre bruk av tilgjengelig bredde, tettere jobbvelger og mindre gjentatt lagringsinformasjon. Originale steg, statusmeldinger og jobblisteidentitet beholdes.
- Steg 3 samler DWM, Siegfried, Arkade og A270/A280 i venstre panel; automatisk vindusåpning, ressursanslag, kjøreplan og indeksstatus i høyre panel. Smalere vinduer bruker vertikal panelplassering.
- Start/Fortsett og flerjobbhandlinger bruker kompakte rader, og Analyse, Resultatvisninger, Kvalitetssikring og Kjøredetaljer deler et breddeavhengig rutenett i Kjøring og Oversikt. Åpne/Lagre som, Nullstill og selektiv deljobbkjøring flyttes til Flere valg, med originalknappenes handlings- og tilgjengelighetsregler.
- Ingen endring av kjøreplan, ressursundersøkelse, preflight, indeksvalg, jobbsikkerhet, Source/Work eller Avansert modus. Eksisterende automatisk vindustilpasning og scroll-reserve beholdes. Praktisk Windows/DPI-akseptanse gjenstår (GUI-002/012/017).

## v0.2.7-a59

- Setup > Indeksering: tre valg for tidlig ressursundersøkelse, med betinget automatikk som standard. Komplett manuelt grunnlag kan gjenbrukes i samme økt med identisk jobbliste, kjøreplan, policy og kjøregenerasjon. Verifiserer fil-/mappesignaturer og aktuell diskplass uten ny dokumentinventering; endret eller usikkert grunnlag undersøkes på nytt. Ingen endring av indeksrevisjon eller obligatorisk preflight.
- Samlet startdialog åpnes før inventar-I/O i Enkel og Avansert, for enkelt- og flerjobbkjøring. Metadatafase for hele omfanget før dokumentfase, bakgrunnsarbeider, løpende fil-/byte-/tidsstatus og ubestemt fremdrift når totalen er ukjent.
- Eksplisitt start med valgte indekser, bare valgte A270 eller ingen indekser. Sikkert kooperativt avbrudd av valgfri undersøkelse, bevaring av ferdige faseanslag, ingen konkurrerende arbeider eller skjult endring av profilmal eller påbegynt jobb. Vis planendring før godkjenning; utelatte indekser kan kjøres som etterarbeid.
- GUI-035–037 implementert på kode-/regresjonsnivå; praktisk Windows/Qt-akseptanse, stor skanning, gjenbruksytelse og faktisk tid/plass gjenstår. Eksisterende plan- og indeksstatus skilles fortsatt.

## v0.2.7-a58

- Felles kjøreplanlegger i Enkel og Avansert: A270/A280 som uavhengige valg, ressurssammendrag per jobb, deljobb- og profilendring for eksplisitt merkede, ikke-kjørte jobber. Gjenbrukbar egendefinert profil kan lagres fra en valgt plan; innebygde profiler beholdes.
- Tidlig, avbrytbar Source-inventering før ordinær enkelt-/flerjobbstart, uten A250/A260 eller dokumenttekst. Grove tids-/plassintervaller basert på XML, dokumentfilstørrelser, formatkandidater og policy; summering av ekstra Work-plass og maksimal midlertidig plass per volum. Nytt anslag ved endret lagringsvalg; ordinær rapportbundet indekskontroll beholdes.
- Registrerte Basic-planer beholdes når de fire hovedkontrollene er uendret; indeksvalg lagres i eksisterende jobbliste og Work-modell. Alle valgte planendringer valideres før mutasjon, og historiske jobber kan ikke nullstilles via den nye planleggeren. Planlagt indeks, sist undersøkt anslag og faktisk indeksstatus skilles.
- Praktisk akseptanse, inkludert native Windows/Qt, fullstendig Work-persistens, store inventarer, estimatkalibrering og ordinær flerjobbkjøring, gjenstår. Ingen OCR, automatiske nye indeksvalg eller nye normative kontroller.

## v0.2.7-a57

- Konsoliderte Analyse-innganger i et kompakt rutenett; beholdt opprinnelige handlinger, enablement og omfang. Enkel-oversikt viser ikke en ekstra resultatknapp når Analyse-inngangen allerede dekker den; Start/Fortsett og separat Funnvurdering beholdes.
- Synlige Detaljer-handlinger i jobb, plan og kjørehistorikk. Historikkens kontekstmeny bruker eksakt jobb-/kjøringsbinding, logg og resultater; ingen kjøring eller vurderingslagring ved navigasjon.
- Lokal geometri per Enkel/Avansert modus, normalstørrelse, skjermrelativ plassering og maksimering via eksisterende a14-kontroller og lagringsintervall. Trygg avgrensning etter tilkoblet skjerm; øvrige dialoggeometrier og native Windows/DPI-akseptanse gjenstår.
- Kjøringsdetaljer og resultatdialog presenterer teknisk status, lokal tid, resultater og advarsler før identitetsfeltene. Enter/dobbeltklikk følger entydig, synlig rad; ingen automatisk kjøring eller vurdering.
- Depotvurdering bruker felles panelorientering og lagrede splitterforhold uten å endre radvalg eller overstyre lagret forhold med gammel førstegangsjustering. Radaktivering åpner lesbart grunnlag; beslutning krever eksplisitt vurderingshandling. Full NAV-/GUI-akseptanse er fortsatt åpen.

## v0.2.7-a56

- Individuelt NAV-/GUI-ToDo-kart med kodebelegg, regresjonsreferanser og resterende akseptanse for 54 NAV- og 34 GUI-punkter. Baseline a55 verifisert; ikke full praktisk akseptanse eller release-kandidat.
- Depotvurdering: filtrert bort eller rad som kun vises som kontekst kan ikke brukes som vurderingsmål. Behold gyldig rad ved filter/oppdatering, tøm detaljer og sperr radhandlinger ved manglende valg. Ukjent teknisk status og ukjent antall vurderingspunkter omfattes av filter for usikkert grunnlag. Ingen ny vurdering eller endring av lagret status.
- Indeksstatus, etterarbeidsdialog og historikk viser lokal tid uten å endre lagret tidsstempel. Indeksdetaljer følger entydig radvalg. Norsk Lukk i evidensdialog; varig regresjonsvern for filtrering, valg og detaljvisning.

## v0.2.7-a55

- Separat A270/A280-indeksstatus i eksisterende jobbliste og Enkel-oversikt, med eksplisitt statuskontroll av alle uttrekk, tidsstempel for siste undersøkelse, dekningsinformasjon og siste registrerte indekskjøringer. Ikke undersøkt, manglende, frakoblet og ferdig med utelatelser holdes adskilt.
- Valgfri flerjobbklargjøring og ordinære individuelle Innsyn-start bruker eksisterende LocalExecutor, kjørelogg, råresultat og operasjonshistorikk. Små indekskvitteringer binder kjøring til valgt rapport og indeksrevisjon. PREMIS Creation bare ved vellykket ny indeks, ikke ved gjenbruk; ingen godkjenning eller ny Noark-kontroll.
- Eksakt forhåndskontroll av rapport, policy, XML- og dokumentinventar og avgrenset etterarbeidskjøring. Eksisterende workflow, kontrollstatus og standardprofiler beholdes. Ordinære A270/A280-operasjoner beholder A260-binding. Full runner-, GUI- og Windows-regresjon er fortsatt akseptansekrav.

## v0.2.7-a54

- Felles kildebevisst Innsyn-søk over eksisterende objekt-, rot-XML- og dokumentindekser, med kildeavkryssing, separate treff-enheter, dekningsstatus, arkivkontekst og verifisert dokumentåpning fra eksakte referanser. Beholder hierarkivisningen og avviser ubegrunnede koblinger.
- Forhåndskontroll av inventar, tid og Work-/tempplass, sekvensiell flerjobbklargjøring med separat metadata-/dokumentvalg, løpende status, kontrollpunkt og grovt resttidsanslag. Ingen ny kontroll for etterarbeid.
- Registrert valgfrie A270/A280-operasjoner, avhengigheter etter A250/A260 og egne profilvalg. Innebygde standardprofiler og historiske jobblister beholdes. Validerte ressursgrenser i Setup; uendret standardpolicy gjenbruker a53-indeks, endret policy gir egen revisjon.
- Kompaktert kilde-/integritetsinformasjon i Innsyn, lagrede splittere og tydeligere manglende søkegrunnlag. Full native Qt-, ordinær runner-/PREMIS-integrasjon og bred GUI-/NAV-konsolidering må fortsatt verifiseres; se backlog.
- a54-fix1: skilt valgfrie A270/A280 fra automatisk A210–A260-evidens- og rapportetterbehandling; beholdt workflow-avhengigheter og separat indeksstatus. Retter metadata-kategoritesten og regresjonsvern for historiske jobber og eksplisitt fortsettelse.

## v0.2.7-a53

- Valgfri dokumentfulltekst i ordinær Work: SQLite FTS5, fysisk dokumentinventar, lokal ekstraksjon av tekstbasert PDF, DOCX og støttede tekstfiler. Ingen OCR eller automatisk distribusjon av indeksen. Ressursgrenser og separate statuser for ikke støttet, ingen tekst, avgrensning, timeout og andre utelatelser.
- Individuell start, løpende fremdrift, avbrudd og fortsettelse med atomisk kontrollpunkt per oppføring; søk i delvis ferdig indeks, treffutdrag, lesing av indeksert tekst og kildebundet dokumentkobling. Ingen ny Noark-kjøring eller endring av tidligere kontrollstatus.
- Inkludert a52-fix2 for Enter i søk og drabar splitter i metadataetterarbeidet. Felles søk, forhåndskontroll av ressursbehov og valgfrie A270/A280 i ordinær kjøreprofil er dokumenterte oppfølgingskrav, ikke implementerte deljobber i a53.
- Praktisk bruk bekrefter avbrudd, delvis fulltekstsøk, fortsettelse og ferdig behandling. Generelle ressurskrav, dekningsbegrensninger og gjenstående akseptanse er dokumentert i [Dokumentfulltekst og indeksering](docs/architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md).

## v0.2.7-a52

- Egen Innsyn-inngang fra aktiv jobb, eksisterende Work uten jobbliste og eksplisitt valgt bevart kopi. A37-basert hierarki, globalt/feltspesifikt søk, sidevis navigasjon og lokal, verifisert dokumentkopi for støttede formater. Flyttet kopi bindes til rapport-, XML- og indeksbytes; bevart Work åpnes skrivebeskyttet.
- a52-fix1: valgfri klargjøring av metadataindekser for ett/flere uttrekk med gjenbruk av A37 og egen rot-XML-indeks for arkivstruktur, løpende journal, offentlig journal og endringslogg. Søk i gjentatte/nøstede felt og attributter, tids- og plassmåling. Ingen ny teknisk kontroll.
- Praktisk metadataindeksering verifisert på tre eksisterende jobber. Enter-feil i objektsøk ble identifisert; fix2 er inkludert i a53 fordi filendringene ikke var med i pushet a52.

## v0.2.7-a51

- Integrert A50s kildebundne metadata-, samlings- og objektvurderinger i Qt-basert faglig status og eksisterende KS-/depotrapportkjede, med verifisert medlemskap, historikk og eksplisitt rapportvalg. Ingen automatisk statusarv eller godkjenning.
- Tydelig mottakervalg og rapportforhåndsvisning, lokale delingsoversikter med SHA-256 for KS og depot. Ikke ferdig ekstern utlevering eller endelig AIP-bevaringsutvalg.
- a51-fix1: rettet stialiasfeil mellom Windows kort 8.3-sti og langt Work-navn ved A32-rapportkobling. Beholdt Work- og rapporttilhørighetskontroll. Presisert obligatorisk commit-tekstgrense til 72 tegn i `AGENTS.md`.

## v0.2.7-a50

- Faglige vurderinger av observerte metadata, verdigrupper, eiere uten felt og enkeltobjekter i eksisterende vurderingsregister; kildeverifisert samlingsomfang, direkte og relaterte indikatorer, historikk og begrunnelse. Ingen automatisk arv av vurdering til gruppemedlemmer eller tekniske funn.
- Gjenbruk av DAKM-standardtekster med proveniens og dokumentert M-ID/versjon. Synlig KS-arbeidsfase, direkte vurdert/ikke vurdert og krever avklaring.

## v0.2.7-a49

- Versjonsspesifikk Noark 5-metadatakatalog for 3.1, 4.0 og 5.0. M-ID-kolonne og søk, eksakt eier-/namespace-/feltstikobling mot XSD; ukjente og flertydige felt får ikke konstruert ID.
- Separate XSD-begrensninger, standardverdier, avleveringsbetingelser og krav-/kontrollreferanser. Generell metadatareferansemodell for senere andre formater; ingen påstand om full normativ dekning eller nye valideringsregler.

## v0.2.7-a48

- Felles intern skrivebeskyttet XML-/JSON-/JSONL-/tekstviser med sidevis originaltekst, struktur, linjesøk, forekomstnavigasjon og integritetsgrunnlag; valgfri ekstern editor via lokal kopi.
- Kompakte grupperte Analyse-innganger, automatiske radvalg, skjulte overflødige sideknapper, Setup-standard for panelorientering. Kjøredetaljer viser sammendrag før filvalg og direkte detalj ved én kjøring.

## v0.2.7-a47

- Generiske metadata- og verdifordelinger for åtte XML-objektnivåer, hele uttrekket og entydig arkivdel; kildeverifisert forekomstinnsyn, gjentatte/nøstede felt og attributter. Egen SQLite-projeksjon, ikke ny valideringsmotor.
- Valgfri panelorientering og lagret splitterforhold i analyseflatene. a47-fix1 stabiliserer native Qt-sortering og arbeidstrådlivssyklus ved metadataindeks/visning.

## v0.2.7-a46

- Individuelle Noark 5-analyser på nivå 1–9, kartlagt U1/U2 og kildebundet avstemming med lagret testgrunnlag og tydelig utilgjengelig/dekningsstatus. Ingen rekonstruksjon av manglende målefelt eller påstand om full XPath-paritet.
- a46-fix1: korrigert Windows-stialias ved Work-/rapportbinding uten å svekke tilhørighetskontrollen.

## v0.2.7-a45

- Statusavhengig inngang i Enkel modus; ferdig jobb viser Oversikt, ikke ny kjøring.
- Fire felles innganger i Enkel og Avansert modus, inkludert videreført klassisk Resultatvisninger og Funnvurdering.
- Detaljer for valgt jobb, planlagt deljobb og faktisk kjøring. Logg og resultat knyttes til valgt run-ID og deljobb; beholdt eksisterende kjøre- og vurderingsregistre.

## v0.2.7-a44

- Statusavhengig startknapp i Enkel modus, åpning av kontrollresultater etter fullføring og vern mot utilsiktet omkjøring (`ae2c2c4004`).
- Varig dokumentasjon av faglig vurdering, DAKM, rapportering, detaljnavigasjon, portabelt innsyn og GUI-ToDo (`23b7c8c784`).

## v0.2.7-a43

- Forbedret Oversikt med tydelig skille mellom historiske og uløste feil, statusfarger og rettelse av sporadisk Windows-feil i Siegfried-inventarkontroll (`9c6f7784dc`).

## v0.2.7-a42

- Stabiliserte knappelayout, synliggjorde splittere, skilte historiske fra uløste feil og innførte tre testnivåer (`e2d12f832b`).

## v0.2.7-a41

- Rettet blinkende flerjobbknapp og stabiliserte knappelayout i Enkel modus (`b6970d6360`).

## v0.2.7-a40

- Rettet blinkende knapper i Enkel modus; tydeliggjorde FEIL og AVVIK med tematilpassede statusfarger i Enkel, Avansert og Kjøredetaljer (`1ffc075176`).

## v0.2.7-a39

- Tydeliggjorde FEIL og AVVIK i Oversikt, nummererte navigasjon og samordnet Fortsett-knapper (`845114bb85`).

## v0.2.7-a38

- A210 utelater upubliserte og bevarte skjulte Siegfried-arbeidsmapper før opptelling og run_id-kontroll. Ferdige kjøringer beholder eksisterende jobb-, Source-, omfangs- og identitetskontroller; ved konflikt vises den konkrete manifeststien og ID-ene. Ingen sletting, flytting eller omskriving av tidligere evidens.
- Faktiske lagrede kjøringer og kjøreloggens nedtrekksliste viser lokal tid fra tidssonebevisste tidsstempler; UTC i originale logger og maskinlesbare filer beholdes. Eldre tid uten kjent tidssone merkes eksplisitt.

## v0.2.7-a37

- Utvidet den eksisterende kildebundne objektindeksen til alle åtte strukturelle XML-nivåer, med sidevis søk i hele uttrekket eller valgt arkivdel, hierarki til dokumentobjekt, direkte metadata og trygg dokumentfilreferanse. Bevarer eldre objektmerknader via opprinnelige objektordninger. Dokumentfil/PUID bruker fortsatt Siegfried-inventaret.
- Direkte objektnavigasjon fra hvert Noark-nivå, løpende søk i objekt- og PUID-visning, tydeligere inngang til eksisterende samlingsmerknader. Detaljvisninger av gjentatte filreferanser og filer uten entydig arkivdelkobling i Dokumentavstemming; ingen nye normative regler eller kjøringer.
- Direkte Analyse, Kjøredetaljer og KS/rapport fra Avansert oversikt, bredere Setup, forsiktig automatisk panelbredde ved store vinduer og manuell tilpasning via Vis. Tilleggsdeljobber beholder riktig visnings-ID uten å bli kjørbare fra historikkraden.

## v0.2.7-a36

- Binder A250 til A260 med verifisert deljobb-ID, varig jobb-/Source-identitet, råresultat, A240-presentasjon og SHA-256. Ved gjenopptakelse av a35-etterkontroll velges bare en entydig vellykket A250 fra samme kjede. Historiske rapporter og eksplisitt rapportvalg beholdes; ingen valg basert på filtid.
- Lagrer rapportbindingen i Work før A260, verifiserer nytt KS-utkast og eksportmanifest og lar A260 fortsette alene. Historiske KS-utkast, merknader og beslutninger beholdes i eksisterende kildebundne registre.
- Samordner status i Enkel/Avansert, jobbliste, arbeidsflyt og Kjøredetaljer; skiller historisk 100 % fra gjenstående etterkontroll, dokumentomfang og tekniske feil. Synlige handlinger for etterkontroll i begge modi.

## v0.2.7-a35

- A140/A210: kobler DWM-kjørings-ID til separat Siegfried-evidens-ID via Work-råresultatet, validerer jobb, Source, dokumentomfang, inventar og kanoniske SHA-256-referanser. Historiske brede eller ukjente skanninger kan ikke gjenbrukes ved etterkontroll; ny A140 må bekreftes.
- A210–A260: bevarer hovedjobb og historikk, skiller fullført historisk kjøring fra verifisert etterkontroll, og viser planlagt gjenbruk eller ny teknisk kjøring per jobb.
- Enkel og Avansert modus: øktbasert lås av fullført kjøregrunnlag, eksplisitt opplåsing, konsekvensvarsling, egen handling for gjenstående etterkontroll og status for separate deljobber. Ingen automatisk faglig godkjenning.

## v0.2.7-a34

- Flerjobb-analyse fra Analyse og Rapport-menyen: eksplisitt utvalg av jobber og originalrapporter, sidevis sorterbare/søkbare tabeller for uttrekk, arkivdeler, faglig status, perioder, metadataavvik og PUID-er. Gjenbruker A33 uten å summere ulike jobber, arve vurderinger eller endre teknisk status.
- Dokumentfilantall fra siste fullførte, kildebundne Siegfried-råinventar med dokumentomfang, unik filsti og SHA-256-kontroll. Historiske brede skanninger, frakoblet eller motstridende Work og manglende evidens vises som utilgjengelige, ikke null. Kildegrunnlag per jobb og avbrytbar, sekvensiell innlasting uten nye kontrollkjøringer.

## v0.2.7-a33

- Samlet kildebundet faglig status i Analyse og KS-arbeidsflaten, med uttrekksnivå, native arkivdel-ID-er og egen gruppe for funn uten sikker arkivdel. Avstemmer komplett KS-funnregister, direkte KS-vurderinger og unike, kildekoblede metadataforekomster i samlingsmerknader uten dobbelttelling.
- Synliggjør lagrede faglige registreringer, sperret grunnlag, interne og valgte sjekklistepunkter, periodevurdering og selvstendige depotvurderinger. Eksisterende arkivdelvurderinger kan velges eksplisitt i a32-rapportgrunnlaget. Ingen arv av uttrekkets beslutning til arkivdeler eller automatisk godkjenning.

## v0.2.7-a32

- Samordnet lagrede faglige merknader, samlingsvurderinger, depot-/periodevurderinger, kontrollkontekst og eksisterende KS-/sjekklistevalg i komplett KS-/depotrapport. Eksplisitt mottakervalg, separat faglig register i HTML/CSV/JSONL, DAKM-proveniens og antall fra verifisert samlingsgrunnlag. Teknisk funnregister beholdes uendret; ingen ny kontroll eller automatisk godkjenning.
- Kilde- og revisjonskontroll før atomisk rapportpublisering; bokmål/nynorsk for overskrifter i faglig tillegg, lagret tekst beholdes.

## v0.2.7-a31

- Én kildebundet samlingsmerknad eller faglig vurdering for alle lagrede avviksforekomster, én verdigruppe, en PUID-gruppe eller et eksplisitt utvalg av forekomster/filer. Fritekst og DAKM-standardtekster med proveniens; antall og omfang vises før lagring. Historiske merknader beholdes i eksisterende rapportbundet register; delutvalg endrer ikke vurderingsstatus for hele PUID-gruppen.
- Eksisterende merknadsregister publiseres atomisk. Nytt samlingsgrunnlag lagres som additivt strukturert felt; ingen normative testendringer eller automatisk depotgodkjenning.

## v0.2.7-a30

- Rettet A210-valg av Siegfried-evidens ved like tidsstempler og beholdt bakoverkompatibilitet med eldre run-ID-varianter (`582297b340`).

## v0.2.7-a29

- Avgrenset Siegfried til entydig DOKUMENT/DOKUMENTER-mappe med undermapper; ingen fallback til hele uttrekket. Eldre evidens beholdes.
- Lagt til dokumentinventarsum og kildebundet avstemming av dokumentobjekter, unike filreferanser, gjentatte referanser og fysisk filinventar i Analyse/PUID-oversikt.
- Skilt nøytral formatmerknad fra faglig avklaringsstatus og beholdt tidligere beslutninger; tilpasset KS-utkast med justerbart vindu, synlige inkluderingsvalg, lys rapportflate og fast kontrollpanel for periodediagram.

- Rettet Qt-importrekkefølgen i statuskortet, slik at A23-regresjonstester med simulerte Qt-moduler ikke forsøker å laste native QtGui.

- Rettet a25-testoppsettet for native statuskort slik at simulert telemetri har samme jobbidentitet som RunTelemetry; alle eksisterende GUI-testkrav beholdes.

## v0.2.7-a28

- Lagt til standardtekststatus og kombinerbare filtre i Analyse og PUID-oversikten, søkbar DAKM-katalog og eksplisitt gjenbruk av samme godkjente standardtekst som separate, sporbare merknader. Skilt standardtekst, merknad og faglig beslutning; ingen automatisk godkjenning.

## v0.2.7-a27

- Integrert felles DAKM-kunnskapsbase med pakkevalidering, språkvalg, PUID- og metadataoppslag samt gjenbruk av standardtekster med revisjonsspor i faglige merknader. Lokal `test.bat` bestått og commit `46c073280` verifisert.

## v0.2.7-a26

- Samlet etterbehandlingsstatus på tvers av jobber og rettet synkronisering av aktiv jobb i Enkel modus; tilrettelegging for DAKM.

## v0.2.7-a25

- Tydeligere kjøretidsmålere, aktivitetsfarger og responsiv layout i seks kjørevisninger.

## v0.2.7-a24

- Verifisert A150-reparasjon, gjenbruk av evidens, fortsettelse av avhengige deljobber og oppdatering av depot- og KS-rapporter.

## v0.2.7-a23

- Samordnet løpende kjørestatus, tidsmålere, fremdrift og navigasjon til kjørelogg.

## v0.2.7-a22

- Håndtering av ikke-blokkerende Arkade-feil, delvis evidens og status Fullført med avvik.

## v0.2.7-a21

- Rettet PRONOM-evidens, delvis evidens og KS-koblinger på tvers av kjøringer.

## v0.2.7-a19

- Rettet gjenopptakelse av avbrutte jobber og gjenbruk av fullførte PRONOM-resultater.

## v0.2.7-a18

- Rettet F06 XPath-strømming og valg av aktiv kjørelogg fra Kjøredetaljer.

## v0.2.7-a17

- Strømmende XPath-behandling for store uttrekk og forbedret feilhåndtering.

## v0.2.7-a16

- Rettet A190 XPath-regresjon, feildiagnostikk og synlig delingslinje.

## v0.2.7-a15

- Automatisk etterbehandling og forenklet GUI.

## v0.2.7-a14

- Tilleggskjøring av deljobber og felles kjøreprofiler.

## v0.2.7-a13

- Fleruttrekkssøk, batch-import og jobblistelagring.

## v0.2.7-a12

- Flerjobb-import og strømmende U1-opptelling; dokumentert arkitekturvalg for Analyse, innsyn og SQLite/JSON.

## v0.2.7-a10

- Sikker kopipublisering ved Siegfried-sluttføring med WinError 5.

## v0.2.7-a9

- Formatvurdering per PUID og kompakt MIN/MAX-visning.

## v0.2.7-a8

- Sorterbare PUID-kolonner, lagret outputmappe og kopieringsvalg.

## v0.2.7-a7

- PUID-gruppering, MIME-kategorier, filnivå, Noark-navigasjon og kopihistorikk.

## v0.2.7-a6

- Noark-kontrollnivåer, filformatvurdering, PUID-filtrering og sikker dokumentkopiering.

## v0.2.7-a5

- Kildeverifisert objektnavigasjon fra arkiv til journalpost og korrigert kildeidentitet.

## v0.2.7-a4

- Kommentarer på flere analysenivåer, sporbar lagring, markører og filtrering.

## v0.2.7-a3

- Analyse med justerbare paneler, felles filtrering og årsdiagrammer.

## v0.2.7-a2

- Analyse med arkivdel- og årsnavigasjon, struktur, metadata og filformater.

## v0.2.7-a1

- Depotkontroll med evidens- og avviksstatus.

## v0.2.6

- Rettet A230-evidens, forbedret filformatvurdering, dokumentasjonsstruktur og releasekontroller.

## v0.2.6-a3

- Verifisert gjenkobling av Arkade PRONOM-evidens, trygg fortsettelse og feildiagnostikk.

## v0.2.6-a2

- Rettet oppstartskobling for Filformatvurdering i Qt.

## v0.2.6-a1

- Omorganisert dokumentasjon og innført varige dokumentasjons- og releasekontroller.

## v0.2.5

- Strømmelesing for A170/A180, modusbytte under kjøring, samlet flerjobbfortsettelse og stabilisert GUI-oppstart.

## v0.2.5-a3

- Samlet fortsettelse av avbrutte og klare jobber i begge moduser.

## v0.2.5-a2

- Integrert A170/A180-rettelser, utvidet arkivdelmetadata og korrigert gjenopptakelse.

## v0.2.5-a1

- Rettet A170 for store uttrekk og modusbytte under kjøring.

## v0.2.4

- Robust flerjobbkjøring, fortsett/nullstill, GUI-forbedringer og automatisk verktøyoppsett; anonymisert releasebeskrivelser.

## v0.2.4-a5

- Automatisk søk, versjonskontroll og lagring av Arkade 5 og Siegfried i Setup.

## v0.2.4-a4

- Automatisk paneltilpasning, lesbare kolonner og vedvarende vindus- og tabelljusteringer i Kjøredetaljer.

## v0.2.4-a3

- Rettet Qt-nedtrekksplassering og autosave-status.

## v0.2.4-a2-a170

- Migrert A170/A180 til Legacy, utvidet arkivdelmetadata og rettet XPath-analyse.

## v0.2.4-a2

- Fortsett og nullstill jobb fra deljobb og kontrollpunkt uten tap av tidligere resultater.

## v0.2.4-a1

- Robust Siegfried JSON-feilhåndtering, gjenopptakelse og synkronisert flerjobbvisning.

## v0.2.3

- Komplett kildebundet Veiledet KS, avleveringskontroller, XML-evidens og skalerbar rapportering.

## v0.2.3-a19

- XML-hierarki, kildeverifisering og presise forekomstankre i Veiledet KS.

## v0.2.3-a18

- Avstemt DWM- og Arkade-kontrollstatus, sikret store rapporter og rettet Windows-stier.

## v0.2.3-a17

- Strømlesing av depotrapporter med SHA-256-kontroll.

## v0.2.3-a16

- Strømlesing av XPath-masterfiler og kildeavstemming mot KDRS Query og Noark.

## v0.2.3-a15

- Fjernet kapasitetsgrenser for KS-funn og PRONOM-statistikk; rettet A260-eksport.

## v0.2.3-a14

- Fjernet 2 000-grensen for KS-vurderingshendelser og innført strømlesing.

## v0.2.3-a13

- Strømmet KS- og depotrapportering, sideinndelt HTML og SHA-256-manifest.

## v0.2.3-a12

- Sidevis Veiledet KS med søk, filtrering, SQLite-indeks og individuelle vurderinger.

## v0.2.3-a11

- Integrert individuelle avleveringsfunn i KS og A260 uten dobbelttelling.

## v0.2.3-a10

- Utvidet M051–M054-avleveringskontroller til Noark 5 v3.1, 4.0 og 5.0.

## v0.2.3-a9

- Kildebaserte M051–M054-kontroller for Noark 5.0 med XSD- og XML-sporbarhet.

## v0.2.3-a8

- Kildebundet SQLite-indeksering og sidevis lesing av store Arkade-funn.

## v0.2.3-a7

- Fjernet hardkodede Arkade-importgrenser og rettet Siegfried-formatgjenkjenning.

## v0.2.3-a6

- Rettet A260 for store Arkade-resultater med strømlesing og sporbar eksport.

## v0.2.3-a4

- Lineær KS-gjennomgang, M-feltkoblinger, flerjobblagring og integrerte A220-storfilrettelser.

## v0.2.3-a3

- Arkade-inspeksjon med standardverdier, avleveringskrav og kildebasert periodekontroll.

## v0.2.3-a2

- Arkade-inspeksjon med M-felt, observerte verdier, XPath og kildehenvisninger.

## v0.2.3-a1

- Inspeksjon av Arkade-funn med XML-forekomster, linjenummer, system-ID og XPath i Enkel modus.

## v0.2.2

- Avhengighetsstyrt arbeidsflyt, kjøreprofiler, KS-vurderinger og rapportering.

## v0.2.2-a12

- KS-arbeidsflate med testfiltrering, faglige vurderinger og evidensbasert eksport.

## v0.2.2-a11

- Automatisk paneltilpasning og lagret arbeidsflate i Avansert modus.

## v0.2.2-a10

- Forbedret kjøreprofiler, batchstart, Qt-oppstart og flerskjermsgeometri.

## v0.2.2-a9

- Samlet kjøreprofiler, deljobrekkefølge og etterbehandling i Setup.

## v0.2.2-a8

- Tre kjøreprofiler, uavhengige Arkade-valg og automatisk evidensbehandling.

## v0.2.2-a7

- Deljobbavhengigheter, evidensbehandling og KS-grunnlag.

## v0.2.2-a6

- Brukerbestemt rekkefølge på deljobber.

## v0.2.2-a5

- Parallell Siegfried-kjøring med konfigurerbart prosessantall og gjenopptakelse.

## v0.2.2-a4

- Fjernet Siegfried-grensen på 250 000 filer; strømmende batch og kontrollpunkter.

## v0.2.2-a3

- Avviksregister, vurderinger og KS-/godkjenningsrapporter med gjenbruk av Work.

## v0.2.2-a2

- Stabilisert Qt-oppstart og gjenåpning av flerjobbkontroller.

## v0.2.2-a1

- Samordnet flerjobblagring i Enkel og Avansert modus og oppstartsdiagnostikk.

## v0.2.1

- Kildebasert krav- og XPath-kartlegging, KDRS-kontroll, faglig avvikshåndtering, KS-/depotrapporter og DIAS/METS-metadata.

## v0.2.1-a16

- DIAS/METS-metadatahåndtering, kildevisning og direkte vurderingsknapper.

## v0.2.1-a15

- Depotsjekkliste med 49 kontrollpunkter, METS-kildevisning og rapportintegrasjon.

## v0.2.1-a14

- Avviksforklaringer, XML-kildehenvisninger og DIAS/METS-sporbarhet.

## v0.2.1-a13

- Integrert faglig funnvurdering og KS-/depotrapporter med Full-rapport.

## v0.2.1-a12

- KS- og godkjenningsrapporter med felles evidensgrunnlag.

## v0.2.1-a11

- KDRS Query Standard/U1/U2-import, XPath-sammenligning og avviksrapporter.

## v0.2.1-a10

- Krav–kontroll-matrise med XPath/XSD-koblinger og kilde-QA.

## v0.2.1-a9

- DOCX-basert kravregister, Word-nummerering og filtrerbar kilde-QA.

## v0.2.1-a8

- Kravkartlegging, KDRS-kontroll og XSD-validering.

## v0.2.1-a7

- Kildebasert kravmatrise for v3.1, 4.0 og 5.0 med XSD-integritetskontroll.

## v0.2.1-a6

- Semantisk verdiregister med stabile menings-ID-er og språkvarianter.

## v0.2.1-a5

- XSD-variantanalyse, diagnostisk validering og verdi-QA.

## v0.2.1-a4

- Metadata- og kravregister med XPath-koblinger og GUI-visning.

## v0.2.1-a3

- XPath-kartlegging, KDRS-regresjonskontroll og versjonsspesifikk XSD-analyse.

## v0.2.0

- Felles Qt-rammeverk for depotets produksjonslinje, arbeidsprofiler, kontroll og faglig vurdering.

## v0.2.0-a6

- Grupperte resultatfaner, lesbar evidens og responsiv panelvisning.

## v0.2.0-a5

- Felles produksjonsstatus, jobbfremdrift og hendelseshistorikk.

## v0.2.0-a4

- Rapportering, faglig depotvurdering og bevaringsoversikt i Qt.

## v0.2.0-a3

- Qt-Ingest med mottak, uttrekk og antivirusarbeidsflate.

## v0.2.0-a2

- Åtte arbeidsområder, profilbasert navigasjon og modenhetsfilter.

## v0.2.0-a1

- Nytt GUI-skall med startside, arbeidsprofiler og fast modusnavigasjon.

## v0.1.15

- Kanonisk resultatmodell, samlet evidens, KS-/godkjenningsrapporter og DIAS AIP-kobling.

## v0.1.15-a16

- OAIS-/DIAS-forankret produksjonslinje og skrivebeskyttet AIP-koblingskontroll.

## v0.1.15-a15

- Pakkekandidat med evidensfiler, rapporter og SHA-256-manifest.

## v0.1.15-a14

- Ferdigstillings- og beslutningsrapport med kontrollstatus og KS-referanser.

## v0.1.15-a13

- KS-rapport med proveniens, arkivdelinnhold, Arkade-avvik og PRONOM-statistikk.

## v0.1.15-a12

- Sporbar KS-rapport for arkivskapers gjennomgang.

## v0.1.15-a11

- Samlet dekningsmatrise for DWM og Arkade.

## v0.1.15-a10

- Arkade Noark og PRONOM i samlet ekstern resultatanalyse.

## v0.1.15-a9

- Dynamisk GUI-layout med justerbar midtdeler.

## v0.1.15-a8

- Kontrollutfall og KS-grunnlag adskilt fra faglig verifikasjon og aksept.

## v0.1.15-a7

- Versjonert kontrollplanutkast og korrigert menyplassering.

## v0.1.15-a6

- Justerbar resultatvisning og evidensdekning.

## v0.1.15-a5

- Evidenskobling, ekstern filoppdagelse og Siegfried JSON-støtte.

## v0.1.15-a4

- Faglige vurderinger og ekstern evidens koblet til kanonisk modell.

## v0.1.15-a3

- Kanoniske resultatdata i GUI med kildevalg og resultatindeks.

## v0.1.15-a2

- Automatisk oppdagelse av Work-resultater og kontrollert kildeutvalg.

## v0.1.15-a1

- Kanonisk Noark-resultatmodell med JSON Schema og sporbarhet.

## v0.1.14

- XML-evidens, XSD-versjonering, standardverdier, lokal erfaringsbase og trygg jobbgjenoppretting.

## v0.1.14-a8

- XML-kildekontekst og gjenoppretting av jobblister på frakoblede disker.

## v0.1.14-a7

- Noark XML-evidens, XSD-versjonering og lokale erfaringsvurderinger.

## v0.1.14-a1

- Flerskjermplassering, lagrede vindusstørrelser og konsollvarsling.

## v0.1.13

- Enkel modus med DIAS-metadata, årsfordeling, Work-håndtering og kontrollkjøring.

## v0.1.13-a3

- Dra-og-slipp, trygg Work-håndtering, valgfri jobbliste og automatisk resultatvisning.

## v0.1.13-a2

- Trinnvis Enkel modus, redigerbar LABEL og fullstendige filstier.

## v0.1.13-a1

- Delvise årstotaler, diagrammer, testrekkefølge og kontrollfiltrering.

## v0.1.12

- Rettet Setup-lagring for Arkade 5 CLI og Siegfried.

## v0.1.11

- Enkel modus, valgfrie kontroller, selvstendig Siegfried og utvidet kjørestatus.

## v0.1.11-a3

- Siegfried-integrasjon, fire valgfrie kontroller, kjørestatus og logger.

## v0.1.11-a2

- Kontrollprofiler, Arkade CLI, PRONOM-import og formatvurdering.

## v0.1.11-a1

- Enkel modus med Source, Work, standardkontroll og resultatvisninger.

## v0.1.10

- Forenklet Setup, lagringsprofiler, fargetemaer og lesbar resultatevidens.

## v0.1.10-a5

- Lesbar evidens, Arkade-tester og fleksibel resultatlayout.

## v0.1.10-a4

- Videreutviklet filformatkontroll og PRONOM-visning.

## v0.1.10-a3

- Fargetemaer, egne farger og fleksibel popup-plassering.

## v0.1.10-a2

- Tydeligere mappevalg, visuelle lagringsprofiler og trygg standardprofil.

## v0.1.9

- Resultatvisning, depotvurdering og portabel håndtering av jobblister og lagringsstier.

## v0.1.9-a4

- Relative stier og kontrollert omkobling av Source, Work og AIP.

## v0.1.9-a3

- Jobboversikt med Work-status og trygg omkobling av flyttede uttrekk.

## v0.1.9-a2

- Depotvurdering per uttrekk og arkivdel med evidens og historikk.

## v0.1.9-a1

- Utvidet resultatvisning, Arkade-dekning og evidensoversikt.

## v0.1.8

- Fleksibelt GUI, selvstendige jobber i Work, kjørehistorikk og rapportering.

## v0.1.8-a14

- Rapportmappevalg og lagring av sist brukte mapper.

## v0.1.8-a13

- Videreutviklet Noark 5-arbeidsflyt og resultatvisninger.

## v0.1.8-a12

- Resultatvisninger, samlerapportering og Qt-arbeidsflate.

## v0.1.8-a11

- Varig kjøreløp per deljobb med logger og resultater.

## v0.1.8-a10

- Selvstendige Work-jobber med identitet, historikk og gjenoppretting.

## v0.1.8-a9

- Selektiv deljobbkjøring, logghistorikk og fleksible loggvinduer.

## v0.1.8-a8

- Varig kjørelogg, historisk status og Work-klargjøring.

## v0.1.8-a7

- Setup, Arkade-kontroll og Work-klargjøring.

## v0.1.8-a5

- Rettet oppstart av opprinnelig CustomTkinter-GUI.

## v0.1.8-a4

- Nytt PySide6-GUI med fleksibel arbeidsflate og jobbliste.

## v0.1.7

- Depotrapportering, periodevurdering, kildeavstemming, DIAS-metadata og mottak.

## v0.1.7-a20

- Felles rapporttjeneste, kildeevidens og gjenfinning av DWM-jobber.

## v0.1.7-a19

- Mottak/Ingest med mottaks- og uttrekksmapper, profiler og depotlogging.

## v0.1.7-a18

- Periodevurdering med KDRS-årsfordeling og faglig vurdering.

## v0.1.7-a17

- Rettet periodevurdering på uttrekksnivå med KDRS-grunnlag.

## v0.1.7-a16

- Årsvolum, periodevurderinger og samlet rapporteksport.

## v0.1.7-a15

- Optimalisert XPath-analyse og videreføring etter XSD-avvik.

## v0.1.7-a14

- Rettet åpning av Resultatvisninger uten depotrapport.

## v0.1.7-a13

- Hovedrapport, separate uttrekksvedlegg og valgfri rapportstruktur.

## v0.1.7-a12

- Rapportprofiler, valgbart innhold og GO-begrunnelser.

## v0.1.7-a11

- Kildesammenligning, Arkade-mengdetall og valgbart rapportgrunnlag.

## v0.1.7-a10

- Oversikt over kontrollgrunnlag fra DWM, Arkade og KDRS.

## v0.1.7-a9

- Mappesøk på flere nivåer og robust PDF-eksport.

## v0.1.7-a8

- Jobbvalg, mappesøk og rapportgenerering.

## v0.1.7-a7

- Rettet rapportoppdagelse og innført GO-vurdering.

## v0.1.7-a6

- Samlet uttrekksoversikt, Arkade, PRONOM og PDF.

## v0.1.7-a5

- Ekstern KDRS-evidens, arkivdelvalg og sporbar rapportering.

## v0.1.7-a4

- KDRS-integrasjon med felles resultatgrunnlag og eksterne kilder.

## v0.1.7-a3

- DIAS METS-kildegjenbruk, metadatamaler og konflikthåndtering.

## v0.1.7-a2

- DIAS METS-feltmapping og Arkade-støtte.

## v0.1.7-a1

- Metadataimport, flerjobbvinduer og resultatvisninger.

## v0.1.6

- Noark 5-arbeidsflyt, Arkade-integrasjon og flerjobbkjøring.

## v0.1.6-a39

- Videreføring etter XSD-avvik.

## v0.1.6-a38

- Stabilisert jobbliste, batchkjøring og kjørestatus.

## v0.1.6-a37

- Stabilisert Noark-batch og sekvensiell klientkjøring.

## v0.1.6-a36

- Stabilisert paneldelere, jobbliste og komplett arbeidsflyt.

## v0.1.6-a32

- Jobbliste, justerbare paneler og effektiv arbeidsmappe.

## v0.1.6-a31

- Stabilisert jobbliste under batch og splitter i hovedvindu.

## v0.1.6-a30

- Utvidet workflowvalg og responsiv GUI for små skjermer.

## v0.1.6-a29

- Utvidet Noark 4-workflow og Arkade Noark 5-test og PRONOM.

## v0.1.6-a28

- Kontrollarbeidsflate og forhåndsdefinerte kjørelister.

## v0.1.6-a27

- Arkade-workflowoperasjoner med automatisk resultatimport og gjenkjøring.

## v0.1.6-a26

- Generell CLI-kjøring og Arkade-integrasjon.

## v0.1.6-a25

- Arkade-søk, kobling og resultatimport.

## v0.1.6-a24

- Generisk uttrekksfunn og massehandlinger for jobber.

## v0.1.6-a23

- Strukturert evidens og arkivdelutvalg i kontrollbehandling.

## v0.1.6-a22

- Kontrollbehandling med evidens, vurdering og arkivdelkontekst.

## v0.1.6-a21

- Resultatvisning, arkivdeler og filformater.

## v0.1.6-a20

- Utvidet analysegrunnlag og visuelle designreferanser.

## v0.1.6-a19

- Periodeprofiler og detaljvisning per arkivdel.

## v0.1.6-a18

- Forbedret resultatvisning og vurdering.

## v0.1.6-a17

- Flervalg og virtuell summering av arkivdeler.

## v0.1.6-a16

- Utvidet arkivdelanalyse og resultatvisninger.

## v0.1.6-a15

- Arkivdelanalyse og oppdatert KDRS-grunnlag.

## v0.1.6-a14

- Ryddet Resultatvisninger og innlasting av oversikt.

## v0.1.6-a13

- Depotvurdering og Arkade/PRONOM-resultatgrunnlag.

## v0.1.6-a12

- Standardisering av dialogvinduer med native Windows-kontroller; endringen ble senere reversert.

## v0.1.6-a11

- Referansemateriale og utviklingsgrunnlag for depotvurdering.

## v0.1.6-a10

- Ny arkivdelvisning og håndtering av utilgjengelig lagring.

## v0.1.6-a9

- Synliggjort manglende datagrunnlag per arkivdel.

## v0.1.6-a8

- Sortering og filterstyrt arkivdelnavigasjon.

## v0.1.6-a7

- Arbeidskø og filter for arkivdeler.

## v0.1.6-a6

- Skjermtilpasset arkivdelvisning.

## v0.1.6-a5

- Arkivdelgjennomgang og materialiseringsstatus.

## v0.1.6-a4

- Native vinduer og utvidet arkivdelvurdering.

## v0.1.6-a3

- Navigasjon og uttrekksoversikt for arkivdeler.

## v0.1.6-a2

- Arkivdelorientert resultatvisning i GUI.

## v0.1.6-a1

- Arkivdelorientert vurderingsrapport.

## v0.1.5

- Arkade-integrasjon, samlet testdekning og resultatvisning.

## v0.1.5-a27

- Forbedret gap- og overlappvisning for DWM og Arkade.

## v0.1.5-a25

- Forenklet resultatvisninger og ekstern evidens.

## v0.1.5-a24

- Tilpasset statuslinje og hovedvindu for mindre skjermer.

## v0.1.5-a23

- Adaptiv statuslinje med prioritert driftsinformasjon.

## v0.1.5-a22

- Rettet Ny jobbliste til å opprette blank JOB-001.

## v0.1.5-a21

- Ny jobbliste i hovedvinduet.

## v0.1.5-a20

- Standard- og brukerdefinerte workflowprofiler.

## v0.1.5-a19

- Direkte åpning og lagring av jobbliste.

## v0.1.5-a18

- Rettet jobbidentitet og Mapper-tilstand ved ny jobbliste.

## v0.1.5-a17

- Rettet resultatsti, automatisk Arkade-import og evidenshåndtering.

## v0.1.5-a15

- Oppdatert Arkade-integrasjon til 2.13.1.

## v0.1.5-a14

- Release readiness-kontroll for Arkade-integrasjonen.

## v0.1.5-a13

- Praktisk akseptansekontroll for Arkade-integrasjonen.

## v0.1.5-a12

- Integritetskontroll for Arkade-integrasjonen.

## v0.1.5-a11

- Arkade-dekningspolicy for DWM-gap.

## v0.1.5-a10

- GUI-visning av DWM/Arkade-gap og overlapp.

## v0.1.5-a9

- DWM/Arkade-gap- og overlappanalyse.

## v0.1.5-a8

- Portabel eksport av Arkade-evidens.

## v0.1.5-a7

- Filtrering og detaljvisning for Arkade-evidens.

## v0.1.5-a6

- Samlet DWM/Arkade-dekning i GUI.

## v0.1.5-a5

- Arkade-evidens i depotvalideringsrapport.

## v0.1.5-a4

- Samlet dekning for DWM og Arkade.

## v0.1.5-a3

- Komplett import og mapping av Arkade-resultater.

## v0.1.5-a2

- Dokumentert mapping mellom DWM og Arkade Noark-tester.

## v0.1.5-a1

- Dokumentert Arkade 2.13.0 Noark-tester.

## v0.1.4-a15

- Rapporteksport for Arkade-analyser og felles rapport-output.

## v0.1.4-a14

- Analyse og vurderingsvisning for Arkade-rapporter.

## v0.1.4-a13

- Ressursbank og håndtering av eksterne testresultater.

## v0.1.4-a10

- Noark-kontrolloversikt og resultatgjennomgang.

## v0.1.4-a9

- RUN-sikker kontrolloversikt og tydeligere vurderingsfunn.

## v0.1.4-a8

- Samlet Noark-kontrolloversikt og rapportflyt.

## v0.1.4-a6

- Parallell jobbkø, Work-utdata og robust jobbtilstand.

## v0.1.4-a5

- Adaptiv parallell batch, jobbnullstilling og feilvarsling.

## v0.1.4-a4

- Parallell kjøring i Core og RUN-sporbarhet.

## v0.1.4-a3

- Adaptiv ressursstrategi og oppstart ved utilgjengelig lagring.

## v0.1.4-a2

- Generisk runtime-miljø og klientmetadata.

## v0.1.4-a1

- Data Workflow Manager-identitet og navnemigrering.

## v0.1.3

- Flerjobbkjøring, sporbare resultater og robust XML-validering.

## v0.1.3-a16.4.8.3

- Forbedret stor XML-validering og isolerte jobbresultater.

## v0.1.3-a16.4.6.9

- Rettet gjenopptak fra feilet operasjon etter lagringsfeil.

## v0.1.3-a16.4.6

- Gjenoppretting og fortsettelse etter lagringsfeil.

## v0.1.3-a14

- Resultatversjoner, foreldet-status og workflow-UI.

## v0.1.3-a13

- Selektiv gjenkjøring og versjonerte resultater.

## v0.1.3-a12

- Forbedret fortsettelse og gjenopptak av workflow.

## v0.1.3-a11

- Masterresultater og ryddet Noark-operasjonsmodell.

## v0.1.3-a10

- Operasjoner, kjøresekvenser og vindusoppsett.

## v0.1.3-a1–a9

- Samlet commit for depotvurdering, annotasjoner, resultatvisninger og Arkade-evidens.

## v0.1.2

- Noark-validering, views og sporbar depotvalideringsrapport.

## v0.1.2-a26

- Depotvalideringsrapport med avvik, vurderingspunkter og sporbarhet.

## v0.1.2-a25

- Definisjonsdrevne views, compositions og målgruppespesifikke presentasjoner.

## v0.1.2-a24

- Maskinell U1/U2-regresjon og ordinær Noark-kjøring.

## v0.1.2-a23

- Noark-profil med standardverdier, kildeproveniens og kunnskapsmodell.

## v0.1.2-a22

- Individuelle Noark-analyser og U1/U2-dekning.

## v0.1.2-a21

- Kvalitetssikret testkatalog og testkjøring.

## v0.1.2-a20

- Systematiske XPath-tester med JSON-resultater.

## v0.1.2-a19

- Rettet jobb- og kildehåndtering og første U1-analyse.

## v0.1.2-a18

- Brukeridentitet og generisk loggarkitektur.

## v0.1.2-a17

- Jobbpersistens, resultathistorikk og GUI-kontrakter.

## v0.1.2-a16

- Jobbprofiler, mappehåndtering og persistens.

## v0.1.2-a15

- Noark-analyse og jobb-/mappehåndtering.

## v0.1.2-a14

- Prosjektstruktur, mappekontrakt og jobblistehåndtering.

## v0.1.2-a13

- Noark-analyse og XML/XSD-validering.

## v0.1.2-a12

- Forberedt generalisering til Data Workflow Manager.

## v0.1.2-a11

- Fortsettelse fra kontrollpunkt i GUI og CLI.

## v0.1.2-a10

- Kjøring av valgt jobb og jobbkontroll i GUI og CLI.

## v0.1.2-a9

- CLI-status for jobblister og enkeltjobber.

## v0.1.2-a8

- Profilbasert installasjon og deinstallasjon for Core, GUI og CLI.

## v0.1.2-a7

- n5wf CLI for headless kontroll og kjøring.

## v0.1.2-a6

- Skilt preflight fra GUI.

## v0.1.2-a5

- Skilt batchkjøring fra GUI med BatchRunner.

## v0.1.2-a4

- Skilt jobbkjøring fra GUI med JobRunner.

## v0.1.2-a3

- Arbeidsområde, kjørelogger, operasjonsstyring og versjonsgrense.

## v0.1.2-a2

- Kontrollpunkt og DIAS-oppsett.

## v0.1.2-a1

- Redigering og ny kjøring av jobber.

## v0.1.1

- Vedvarende jobblister og lokal batchhåndtering.

## v0.1.1-a2

- Jobber med individuelle kilde- og målkataloger.

## v0.1.1-a1

- Første jobbfunksjonalitet; samlet kjøring ennå ikke implementert.

## v0.1.0

- Første release av Noark 5 Workflow Manager.

## v0.1.0-a10

- Rettet plassering av PREMIS-logg i outputmappe.

## v0.1.0-a9

- Husket tidligere mappevalg per operasjon.

## v0.1.0-a8

- DIAS-pakking med utvidet fil- og mappehåndtering.

## v0.1.0-a7

- DIAS-filhåndtering og automatisk testlogging.

## v0.1.0-a6

- Forbedret metadata i DIAS-dialog.

## v0.1.0-a5

- Skriftsskalering.

## v0.1.0-a4

- SIP-/AIC-pakking.

## v0.1.0-a3

- GUI-oppdatering.

## v0.1.0-a2

- GUI-oppdatering.

## v0.1.0-a1

- Første commit og etablering av prosjektet.

## Merknader til historikken

- v0.2.7-a11 og a20 er ikke særskilt dokumentert i de gjennomgåtte commitmeldingene; de er derfor ikke gitt egne oppføringer.
- Enkelte eldre commitmeldinger har motstridende versjonsangivelser. Committene `a0d8b0358` og `44dccb01a`, før v0.1.3-releasen, omtaler automatisk Noark-jobboppdagelse, Robocopy-logg og batchkjøring med v0.1.4-a15/a15.1 i meldingen. Committene `3b8a00074` og `f30a0fa8a` i utviklingen mot v0.1.5 omtaler depotvurdering, Arkade-evidens og testdekning med v0.1.3-a11/a12 i meldingen. Disse er ikke omnummerert på antakelse.
- En separat ordinær v0.1.4-release er ikke bekreftet i det gjennomgåtte grunnlaget.
- Midlertidige commits, rene skjermdump- og testresultatcommits er ikke egne endringspunkter.
- Fremtidige deltaer bør oppdatere denne filen med faktiske endringer. Detaljert teknisk dokumentasjon beholdes i `docs/`.
