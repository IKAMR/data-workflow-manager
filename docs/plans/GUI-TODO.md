# DWM – løpende GUI-ToDo

## v0.3.3-a3 – praktisk pakkeimport og vindusfeil

- Implementert: ordinære maksimer/minimer/lukk-knapper; felles modal
  eiersøk og exec_owned bruker Qt-metoden direkte også når en DWM-widget
  har et attributt `window`. Ikke endret modalitetskontrakt.
- «Importer hovedmapper …»: velg én, to eller tre uavhengige kilder,
  rekursivt direkte innhold. «Legg til mappe …»: hovedmappe direkte
  eller valgfri undermappe/innhold i valgt mål. Drag/drop til treet:
  hovedmapper/upakket SIP-rot direkte, andre stier i valgt mål.
- Utvid/sammenfold, behold valgt rad/utvidelser ved oppdatering; eksplisitt
  SIARD-rolle, SWM-forslag for organisert/referansestruktur og
  DBPTK, DWM-historikk med avkrysning. Kilde- og jobbdata uendret.
- Test i Windows: maksimer, normaliser, åpne fil-/mappevelgere og
  nested bekreftelser over riktig vindu, drag tre mapper, tomme mapper,
  kollisjon, ferdig AIC, manuell supplering og lagre/åpne utkast.
  Sjekk store mapper og høye DPI; ingen generell GUI-akseptanse ennå.

## v0.3.3-a2 – felles pakkeplan

- Ny DIAS-pakke og Fra valgt jobb åpner samme Qt-arbeidsflate.
  Eksplisitt valg av arkivversjon, Job/Work-opplysninger kun read-only.
- Venstre metadata, høyre virtuelt TAR-tre med lazy undernoder,
  genererte metadata låst, opprinnelse, kilde, bytes, antall; ytre
  AIC-struktur separat som forklaring. Import, filer/mapper, opprett,
  fjern, flytt, oppdater kilde og eksplisitt godta ny filversjon.
- SWM- og Work-forslag er ikke automatisk inkludert: velg konkret
  rapport/versjon/loggomfang, aldri ukritisk flerjobblogg. Lagre nytt
  lokalt utkast utenfor kilder, åpne senere og kontroller ved endring.
- Ekstern AIC-kontroll i worker; produktsjekk streng. Åpne native
  Qt/DPI og Windows test.bat; stor import/kildescan, dialoggeometri,
  reell rapportversjon, flere jobber, fremdrift/avbrudd og EPP-test.
  Ingen generell GUI-/bevaringsaksept på grunnlag av syntetiske tester.

## v0.3.3-a1 – selvstendig DIAS-pakkejobb

- Implementert: Bevaring → Ny DIAS SIP/AIC-pakke – KDRS / EPP; åpner
  uavhengig av valgt jobb, krever avsluttet pågående kontroll.
- Tre mappevalg eller ferdig SIP-rot, separat utdatamappe og 16 ET-felt;
  METS-import med eksplisitt erstatning av disse feltene. Ingen endring
  av aktiv jobb, kilde eller kanoniske Work-felt.
- Worker, fase/fremdrift, avbrudd, lokalt verifikasjonsresultat og AIC/IP.
  Gjenstår: native Windows/Qt eierplassering, forstørret font/DPI,
  store filer, avbrudd og lukking under pakking; gjentatt pakking med
  annen kilde mens tidligere jobb fortsatt valgt. Ved ferdig pakke
  test EPP-ingest separat. Senere eksplisitt tidligere-jobb-gjenbruk.

## v0.3.2 – praktisk releaseakseptanse

Forrige alpha a35 har bestått full test.bat. Praktiske testpunkter under
a1–a35 beholdes der de ikke er bekreftet; sluttversjonstesten gjenstår.
Prioritert rekkefølge: to skjermer med 5/6 og depotkladd, merknadsretting
og historikk, søk/avgrensning i XML og eksakte funn, rapportvalg/forhåndsvisning
med reelle vedlegg, eksisterende Work og stasjonsbytte, native Windows/DPI.
Ingen ny generell GUI-akseptanse erklæres ved versjonsbytte.

## a35 – praktisk akseptanse

- GUI-244/245: åpne steg 5 på skjerm 1, steg 6 på skjerm 2. Hold
  «Vurder / lagre …», «Rediger samlet merknad …» og depotkladd åpne
  etter tur. Bytt arkivdel i steg 5, søk i arkivstruktur, vis år/perioder
  med stolper og matrise, åpne PUID/objekt og XML. Steg 6 skal beholde
  rad/filter/kladd, og vindu 5 skal ikke blokkeres av redigering i 6.
  Lukk og gjenåpne 6; kontrollér jobblås, ingen dobbelt editor og
  oppfrisket oversikt etter lagring. Native Windows/DPI ikke bekreftet her.
- GUI-246: «XML-innsyn …» i steg 5 eller 6. Søk
  arkivdelstatus + Aktiv periode, avgrens til arkivdelens system-ID.
  Søk M053 i 5.0 med verdi, dobbeltklikk et treff, se riktig objektsti,
  lesbar kontekst og originaltekst. Prøv minifisert XML, duplikat-ID,
  manglende kildetilgang, lange verdier og avbrudd.
- GUI-247/QA-035: 6 → Funn og vurderinger → Kontekstanalyse av funn.
  Velg status-/avskrivningsgruppe, grupper på saksansvarlig og
  saksbehandler, se registrerte roller, unike saker og JP, velg konkret
  delgruppe, «Samlet faglig merknad for delgruppen …». Kontroller
  forhåndsviste kildeposter, historikk og rapportvalg. Test både
  uavklarte og tidligere vurderte, duplikate ID-er og Arkade-sammendrag
  uten eksakt XML-kobling. Ingen navn i generert forslag.

## a34 – praktisk akseptanse

- GUI-239: steg 6, Helhetsoversikt og Måleverdier (alle); dobbeltklikk
  Arkiv, Arkivdeler, Klassifikasjonssystemer, Klasser, Mapper,
  Registreringer, Dokumentbeskrivelser, Dokumentobjekter og Fysiske
  dokumentfiler. Sjekk ett objekt, liste, underobjekter, kontekst, metadata,
  valgte omfang, søk, sidevisning og samme rad ved retur.
- GUI-240/241: de 11 standardverdisammenligningene i JOB-003 skal grupperes
  som fem M-ID-er, ikke summeres på tvers av versjoner. Velg M300 5.0
  og en konkret ekstra verdi: dokumentbeskrivelse, eksakte forekomster,
  dobbeltklikk eier, XML; M500/M502 krever eksplisitt nivåvalg når flere.
  Kontroller aktuell referanse og lagret kilde separat.
- GUI-242: alle fysiske filer uten PUID-forvalg, sidevis søk. Dobbeltklikk
  verifisert kobling og åpne dokument som verifisert kopi; ukjent/
  flertydig kobling meldes. Ingen automatisk filutkopiering.
- GUI-243: dokumentindeksering med lange/korte/tomme filstier skal ikke
  få fremdrift eller knapperekker til å hoppe. Åpne steg 6 på DELL U2412M
  og hovedskjerm, endre størrelse og maksimer/gjenopprett. Knappene i
  bunnen skal være synlige; ingen QWindowsWindow-geometrivarsel ved åpning.

## a33 – praktisk akseptanse

- GUI-236: velg et individuelt vurdert funn i steg 6 med filter Alle,
  klikk Rediger individuell merknad, rett skrivefeil. Kontroller
  opprinnelig faglig status, dato, ansvarlig og rapportvalg.
- GUI-237: velg tidligere vurdert gruppe, klikk Rediger samlet merknad;
  én korreksjon i logg, ingen nye faglige hendelser. Revurder samlet faglig
  er en annen handling. Se tidligere rettelser ved gjenåpning.
- GUI-238: steg 5/7 → depoteditor → rett ingress og/eller hovedtekst →
  Lagre tekstkorreksjon. Kontroller fanen Teksthistorikk, uendret
  vurderings-ID, dato, status og vedtak. Formelle endringer krever
  separat faglig revurdering.
- RAP-176: forhåndsvis rapport, rett tekst, verifiser at gammel
  forhåndsvisning sperres og ny rapport bruker korrigert tekst.

## a32 – konkret akseptanse

- GUI-231: steg 7 → Registrer depotvurdering → flytt til skjerm 2, skriv
  kladd; gå tilbake til steg 6 og undersøk arkivdel på skjerm 1; lagre
  kladd mot opprinnelig omfang. Kontroller advarsel ved forkasting/endring.
- GUI-232: steg 6 → Funn og vurderinger → vurderingsstatus Alle →
  tidligere vurdert gruppe → Rediger samlet merknad. Individuelt
  revurdert medlem og nye uvurderte medlemmer skal ikke endres.
- GUI-233–235: dobbeltklikk gruppe, deretter enkeltfunn; se dokumentert
  XML-kontekst eller kilde. Åpne standardverdioppsummering, velg
  sammenligning/verdi og faktisk forekomst, M-ID-katalog og Arkade/PUID.
  Ingen falske koblinger ved utilstrekkelig kildegrunnlag.

## v0.3.2-a31 – trinn 7 og rapportvalg

- [ ] Velg hele uttrekket, deretter en arkivdel: pin hovedstatus og «Vis
  hovedvurdering …» skal fortsatt vise riktig heluttrekk; klikk knappen
  for å se ingress/hovedtekst. Vis alle statuskolonner og scroll til
  eksakt heluttrekksrad, verifiser egne arkivdelvurderinger.
- [ ] Åpne «Registrer depotvurdering …»: gamle begrunnelser ligger i
  hovedtekst, ingress kan fylles ut. Endret beslutning/tekst lagres som
  ny revisjon, ikke automatisk ved åpning. Rull lokalt i editoren.
- [ ] Maksimer/gjenopprett trinn 7, endre splitter, «Tilpass paneler»,
  skift faner og tema, prøv Info nederst, DPI og lengre tekster;
  kolonner tilpasses innhold og bredde, manuelt drag beholdes.
- [ ] Velg faglige vurderinger: les sperreårsak, bekreft at ingen
  uverifisert post blir valgbar. Kontroller mulig motstrid og kort
  «Akseptabelt avvik». Automatisk bredde etter innlasting/filter.
- [ ] Rapportparametere: ingress ja/nei, hovedtekst øverst/senere/utelatt;
  generer alle presentasjonsmaler, PDF/DOCX/ODT. Omit skal også utelate
  tekst i registerfiler. Native Qt og full test.bat gjenstår.

## v0.3.2-a30 – trinn 6, bunnhandlinger alltid synlige

- [ ] Åpne 6. Faglig gjennomgang med eksisterende jobb; maksimer. Se
  toppinformasjon, nivåmeny og alle relevante bunnknapper samtidig.
  Ingen dialogomfattende vertikal scrollbar. Tabeller/detaljer ruller
  uavhengig; på liten skjerm kan høyre faneside rulle.
- [ ] Bytt struktur-/avviksvei og faner (inkl. periode og år), rull en
  lang tabell, endre størrelse, maksimer/gjenopprett, prøv laptop/DPI
  og større global skrift. Bunnfeltet bryter knapper ved trang bredde.
- [ ] Åpne samlet vurdering og returner. Valgt omfang, navigasjon,
  korrekt aktivering, eksisterende geometripreferanse og knappefarge
  beholdes. Ingen ny kjøring eller endret vurdering ved resize.
- [ ] Kjør native PySide6-regresjon og full test.bat. Øvrige dialogers
  scroll-reserve må fortsatt fungere.

## v0.3.2-a29 – brevutkast og sluttkontroll

- [ ] Velg Faglig brevutkast; kontroller forslag til avtale/pakkenummer
  og registrer eventuell faktisk journalreferanse og mottaksdato.
  Bytt mal og profil: feltene gjelder jobben/rapporten, ikke profilen.
- [ ] Generer alle standardomfang med og uten rapportbygger; kontroller
  første side, faktisk vedleggsvalg, fullstendig register og samme
  faglige status i PDF/Word/Writer. Endret brevfelt krever ny preview.
- [ ] Reelle produksjons-/HIST-/SIARD-leveranser: sammenlign kilder,
  relasjoner og dokumentversjoner mot brev og faglig kontroll.


## v0.3.2-a28 – leveransekontekst

- [ ] Rapportprosess → Migrering, uttrekk og dokumentversjoner →
  Registrer / rediger. Velg produksjon/HIST, migrering og kilde.
  Registrer relaterte Noark-/SIARD-ID-er og dokumentversjonsroller.
- [ ] Lagre, åpne samme jobb igjen, bytt jobb og kontrollrevisjon.
  Ingen reuse mellom jobber; eldre revisjon krever eksplisitt ny lagring.
- [ ] Generer med og uten kontekst i alle standardomfang og tilpasset
  rekkefølge. Kontroller faktiske R08/R09/R15, standardtekstforslag,
  PDF/Word/Writer og uendrede tekniske tellinger/vedlegg.

## v0.3.2-a27 – rapportbygger og brevmal

- [ ] Depotprofil → Rapportbygger → Kapittelrekkefølge, tekster og mal:
  dra gruppene, velg og ordne eksakte tekstrevisjoner, lagre variant.
  Bytt omfang og depotprofil; behold gamle og nye valg.
- [ ] Velg Enkel/Medium/Full uten LEGO. I rapportdialogen overstyr
  rekkefølge, tekstvalg eller presentasjonsmal; lagre kun eksplisitt.
  Kontroller at ny egen rapportprofil bevarer hele varianten/vedlegg.
- [ ] Importer profil på klient uten eksakt tekstrevisjon. Generering
  skal sperres til import eller eksplisitt fjerning/ny binding.
  Ingen automatisk bytte til nyeste revisjon.
- [ ] Generer standard, kort sammendrag og faglig brevutkast:
  faktisk ren førsteside, samme identitet/vurdering, riktig kapittel-
  og tekstrekkefølge, komplett register, PDF/Word/Writer og vedlegg.

## v0.3.2-a26 – standardtekstforslag

- [ ] Opprett tekst med {{system_name}}, {{archive_creator}} og
  {{report_date}} i eksisterende standardtekstregister; ny revisjon
  med valgfritt vilkår. Import/eksport av begge revisjoner.
- [ ] Prøv treff, ikke treff, manglende felt og teknisk status.
  Kontroller kildevisning, rediger bekreftbar tekst, utelat annet,
  avbryt hele genereringen; uavklart forslag skal ikke kunne tas med.
- [ ] Endre rapportparameter, generer på nytt og bekreft på nytt.
  Kontroller faktisk PDF, Word, ODT, HTML, manifest og at utelatt
  tekst/verdier ikke finnes i pakken. Native Qt/Windows gjenstår.

## v0.3.2-a25 – standardomfang, gjenbrukbar tekst og forside

- [ ] Velg Enkel/Medium/Full direkte. Ingen krav om å vise LEGO.
  Åpne «Vis og tilpass LEGO-moduler», endre vedlegg og skjul igjen
  uten å miste valgene; bytte av standardprofil bruker den valgte profilen.
- [ ] «Standardtekster»: opprett ny tekst, velg flere statiske revisjoner,
  ny revisjon uten at tidligere forsvinner, importer identisk og
  konfliktende revisjon, eksport og gjenimport. Dynamiske felt håndteres fra a26 (se ovenfor). Avbryt skal ikke endre aktive valg.
- [ ] «Kort sammendrag som første side»: prøv samme grunnlag med/uten.
  Kontroller ren første PDF-side, Word-sideskift, Writer, vedlegg,
  manglende samlet vurdering og faktisk kontrollstatus.
- [ ] Senere: velg versjonerte tekster og faste presentasjonsmaler
  i eksisterende profilbygger; ikke krev LEGO for standardrapporter.

## v0.3.2-a24 – rapportnavigasjon og målbilde

- [ ] Generer fagrapport med A–D og E i PDF/Word. Filvelgeren viser
  hvilken rapport som inneholder hvilke vedlegg; HTML-vedlegg åpnes
  separat, PDF/Word viser integrerte vedlegg etter hoveddelen.
- [ ] Test selektive A–D og uavhengig E for PDF og DOCX/ODT, inkludert
  ingen vedlegg. Kontrollér innholdsfortegnelse, bokmerker og
  Word F9; faktisk rapport må ha samme innhold som manifest.
- [ ] Senere a25–a27: samme rapportbygger med ressursregister, godkjente
  tekstforslag, R-moduler og klargjort effektiv profil; vis kilde,
  status, manglende grunnlag og valgt format uten ny rapportmotor.

## v0.3.2-a23 – rapportopprydding

- [ ] Windows: generer komplett rapport med ODT på klienten der
  WinError 145 ble observert. Verifiser forhåndsvisning, eksport og
  åpning av alle valgte formater; ingen rapportfeil bare ved låst
  midlertidig Writer-profil.
- [ ] Ved vedvarende lås: se separat status om utsatt opprydding og
  kontroller at rapporten beholdes; kontroller automatisk ny rydding
  etter at låsen slippes og ved ny DWM-oppstart.
- [ ] Kontroller at faktisk konverteringsfeil og avbrudd fortsatt
  vises og at tidligere rapporter ikke røres.

## v0.3.2-a22 – brukerregistrering

- [ ] Ny Windows-bruker/klient: DWM viser obligatorisk registrering med
  fem felt før hovedvinduet. Avbryt/lukk: ingen jobb åpnes eller kjøres.
- [ ] Full profil lagres lokalt; neste start uten ny dialog.
  Eldre profil preutfylt, kompletter organisasjon/kortnavn uten ny bruker-ID.
- [ ] Sjekk safe mode, liten skjerm, ugyldige felter og lagringsfeil.
  Uleselig eksisterende profil skal ikke erstattes automatisk.
- [ ] Senere: aktiv DWM-bruker synlig i hovedvindu, registrer/velg/bytt
  blant flere identiteter; avklar serverinnlogging og status ved kjøring
  sammen med eksisterende frontend/backend-plan (USER-04–07).

## v0.3.2-a21 – vinduer og rapportkontekst

- [ ] Steg 5–7: åpne, endre størrelse, lukk og åpne igjen; kontroller
  separate størrelser på samme og annen skjerm. Steg 6 sin snarvei til
  steg 7 er arbeidsflytsteg, ikke Noark-strukturnivå.
- [ ] Steg 7: bytt Info til høyre/nederst, dra splitter, bytt tilbake og
  åpne på nytt. Begge fordelinger skal huskes lokalt.
- [ ] Alle modale dialoger i DWM: åpnes over faktisk kallende vindu,
  på samme skjerm; nested meldingsbokser, filvalg, bekreft eksport og
  eksportert-melding. Lukk/avbryt skal gi fokus tilbake; ingen global topmost.
- [ ] Setup → Brukerprofil: kompletter organisasjon og kortnavn; åpne ny
  rapport, identitet fra bruker og samme bruker-ID; kontroller mot info.xml
  og valgt depotprofil; avvik skal kreve bekreftelse.
- [ ] Rapport: korrekt arkivskaper/-eier, systemversjon og lokal historie,
  standard rapportmappe parallelt med dwm. Kontroller alle innholdsprofiler
  og vedlegg; endre leveransemetadata etter forhåndsvisning skal sperre eksport.
- [ ] Importer sentralt register i DWM-format, gjenbruk entydig generell
  beskrivelse, ikke gjenbruk lokal historie. Kontroller tvetydige treff.

## v0.3.2-a20 – rapportdialog og LEGO

- [ ] Rapportdialog: ingen mottakervelger; fire kontekstroller, ikke
  signaturer. Sjekk at jobbverdier beholdes ved profilbytte.
- [ ] Formatfeltet alltid synlig ved skjulte parametere: HTML fast,
  PDF/DOCX/ODT uavhengige; velg bort alle og generer HTML.
- [ ] Uten Writer: profil med ODT viser forklaring, ODT tas bort for
  økten uten å endre lagret profil; HTML/PDF/DOCX fungerer.
- [ ] Med installert eller portabel Writer (DWM_LIBREOFFICE): velg
  ODT alene og sammen med PDF/DOCX. Kontroller E-avkrysning.
- [ ] Bytt Enkel/Medium/Full; endre A–D, hoved- og detaljmoduler;
  verifiser samme effektive utvalg i HTML og dokumenter. Inkludert
  hovedrapport/funnregister når alle valgfrie moduler er fravalgt.
- [ ] Kopier eldre konfliktvariant eksplisitt til ny faglig variant;
  behold gammel variant. Kontroller lagring, gjenbruk og import/eksport.
- [ ] Vurderingsdialoger og faglig arbeidsflate: én «Ta med»-avkrysning.
  Historisk valgt i KS eller depot vises valgt, begge av vises av.
- [ ] Praktisk akseptanse av forhåndsvisning/eksport, alle formater og
  begge klienter; kontroller ingen overskriving eller nye tekniske funn.

## v0.3.2-a19 – husk stasjonen for jobblisten

- [ ] Åpne flyttet v5-jobbliste: bekreft for denne åpningen, husk stasjon
  for denne jobblisten, avbryt. Avbryt er standard. Vis gammel → aktuell.
- [ ] Husk, avslutt DWM, start på nytt, åpne samme listesti:
  ingen ny stasjonsdialog dersom Work-referanser og kandidat verifiseres.
- [ ] Glem husket stasjon via Eksisterende jobber, åpne igjen; dialog
  skal vises dersom flytting stadig detekteres.
- [ ] Endre diskbokstav, opptatt gammel stasjon, feil UID og flere
  kandidater; aldri bruk uverifisert preferanse.
- [ ] Test begge arbeidsmoduser, nylig brukt/startup, normal lagring,
  lang knappetekst og flere skjermer. Ingen ny uttrekkskjøring.

## v0.3.2-a18 – visuelt resultat etter Work-reparasjon

- [ ] Åpne rehabilitert Work: grønt resultatbanner, 259/259 og 0 aktive avvik. Ny dialogøkt skal ikke påstå en historisk reparasjon uten grunnlag.
- [ ] Ved en avgrenset syntetisk test med fire avvik og vellykket reparasjon: før/etter, grønn hake på alle fire historiske rader, 0 aktive avvik og klart valgfri planundersøkelse.
- [ ] Ved restavvik, ufullstendig lesetest eller manglende tidligere sti: rød/gul status, ikke grønn bekreftelse; historikken beholdes.
- [ ] Kontroller planstatus med 7 kontrollerte objekter / 0 forslag / 0 sperrer. Må ikke forveksles med full lesekontroll.
- [ ] Test r02-forankring på widescreen og ved flere skjermer, kolonnebredder, kontrast og fokusretur; 7-Zip og kollegas konto.

## v0.3.2-a17 – Work-tilgang, behold avvik

- [ ] Samme minnepinne: fire tilgangsavvik i ordinær visning, fire originale rader i plan og to navngitte sperrede filsett. Kontroller riktig scope, detalj og kolonnesortering.
- [ ] Velg én fil og undersøk: behold øvrige tre rader, også hvis ACL-lesing feiler. Reparasjon sperret ved ufullstendig plan.
- [ ] Prøv som administrator: behold ordinær snapshot, skill administratorplan og ordinær lesbarhet. Test UAC avslag, ingen automatisk reparasjon.
- [ ] Ved bekreftet reparasjon: ordinær ny kontroll, vis tidligere rader med lesbar/fortsatt avvik/ikke verifisert; test delvis eller avbrutt kontroll.
- [ ] Kontrollér liten skjerm, kolonnebredder, Lukk/tilbake, gjentatt åpning. Verifiser med kollegaen og 7-Zip.

## v0.3.2-a16 – Work-tilgangsdialog

- [ ] Åpne jobb med fire tilgangsavvik; sammenlign telling og full/ufullstendig dekning mot a15.
- [ ] Sorter status, objekttype, navn, sti; velg spesifikk fil etter sortering og bekreft korrekt sti i reparasjonsplan. Ingen handling ved sortering eller markering.
- [ ] Velg mappe, fillås, manglende fil, lenke, ukjent type; individuell filreparasjon skal være utilgjengelig.
- [ ] Kontroller på nytt er lesende; Lukk er norsk; full sti i detaljfelt og verktøytips. Endre kolonnebredde og vindusgeometri, gjenåpne, tilbakestill og test liten skjerm/DPI.
- [ ] Undersøk kjente filer, se foreslåtte objekter, sperrer og forelder-DACL; test UAC avslag/godkjent og verifiser ordinær tilgang uten ny uttrekkskontroll.

## v0.3.2-a13 – lokal datamappe

- [ ] Windows: Setup – Generelt – Datamappe viser korrekt rot og åpner Explorer.
- [ ] Førstegangs oppstart med eldre Noark5WorkflowManager og DWM: kontroller
  faktiske depotprofiler, to logoer, systemprofiler inkl. delsøk, rapportprofiler,
  brukernavn, oppsett, jobblistehistorikk og vindus-/tabellpreferanser.
- [ ] Gjentatt oppstart skal ikke duplisere data eller gjeninnføre slettede profiler.
- [ ] Kontroller _migration ved konflikt og at Source/Work ikke endres.

## v0.3.2-a12 – praktisk profil- og rapportbyggerakseptanse

- [ ] Velg Default og Enkel/Medium/Full for hver rapporttype. Tilpass
  valgene for jobben uten å endre Default.
- [ ] Depotprofil: opprett IKAMR, kopier ønskede a11-varianter, velg bred
  og smal logo, bygg ingressrekkefølge, velg dokumentdeler og formater.
  Kontroller visuell eksempelvisning før lagring.
- [ ] Bruk varianten i rapportprosessen, generer full forhåndsvisning,
  åpne PDF/DOCX/ODT, kontroller topp, sideskift, kompakt logo og vedlegg E.
  Velg bort et vedlegg uten å miste komplett funnregister.
- [ ] Eksporter og importer profil på annen klient uten original logosti;
  kontroller at lokale jobbdata ikke følger med.
- [ ] Trinn 6–7: blå neste-knapp, samme aktive jobb, retur og ingen endret
  faglig/teknisk status. Full harmonisering av vindusflyt gjenstår.

## v0.3.2-a11 – rapportprofilakseptanse

- Velg Kort/Middels/Full; rediger bare ønskede byggeklosser. Lagre som ny
  profil med eget navn og logo, sett standard per rapporttype, lukk og
  gjenåpne. Mottaker, lokal historikk og Work må ikke overskrives.
- Eksporter JSON, importer på annen klient under samme/nytt navn; logo uten
  avhengighet til opprinnelig nettverkssti. Konfliktbekreftelse og sletting,
  norsk avbrudd. Kontroller native Qt på begge Windows-klienter.
- Direkte generer/eksporter: mottakervarsel, frossen manifestkontroll,
  eksportbekreftelse og avslutningskvittering; ingen automatisk sending.
  Avbryt under generering og under bekreftelse. Åpne eksisterende målmappe
  før rapportgenerering. Test også visning/splitter og flyt fra begge innganger.

## v0.3.2-a10 – faglig overview og rapportflyt

- [ ] Velg Merknader/depot for jobb med tidligere KS-vurdering, både hele
  uttrekket og entydig arkivdel: grupper, direkte vurderte, rapportvalg,
  separate ordinære merknader, formell depotvurdering og restpunkter.
- [ ] Dobbeltklikk samlevurdering for status, full begrunnelse og kildeposter;
  åpne eksisterende Faglige registreringer for videre arbeid. Test tilbake,
  bytt jobb/profil og oppdater etter ny merknad. Ingen feilaktig arvet vedtak.
- [ ] Manglende / flerfoldig lagret indeks skal gi ukjent, ikke 0 eller
  automatisk indeksbygging. Eksplisitt faglig arbeidsflate beholder tidligere
  verifisert oppstart/klargjøring.
- [ ] KS, depot og intern: konklusjon før innholdsoversikt, alle kapitler
  klikkbare; rapportformater, norsk Avbryt, ufullstendig profil, logo og
  normal PDF/Writer/Word-sideflyt. Retest avkryssingsmatrise og frosset eksport.
- [ ] Ordinær og native test.bat, inkludert åpne/lukke/bytte kontekst under
  lesing. Ingen ny godkjenning fra rapportgenerering.

## v0.3.2-a9 – praktisk rapportakseptanse og native test

- [ ] Dra vannrett håndtak, vis/skjul parametere, endre størrelse, avslutt og
  åpne igjen; kontroller husket andel og synlige knapper på mindre skjerm.
- [ ] Test detaljmoduler individuelt, KS/depot/intern og kort/middels/full.
  Ingen valgte merknader eller kildeposter skal forsvinne fra råregister.
- [ ] Avstem restpunkter mot informasjon, alle eksakte samsvarsgrupper og
  klikkbare G-referanser; ingen automatisk lagring.
- [ ] Test logo, profilsøk/gjenbruk, PDF med/uten E, Word og Writer.
- [ ] Kjør `test.bat native`, kontroller de 15 tidligere native feilene;
  ikke godta at de blir hoppet over som erstatning for faktisk test.
- [ ] Kjør ordinær `test.bat` og releaseport før avslutning.

- a8: Valgfri redigerbar LibreOffice Writer-rapport (.odt) for KS/depot/intern pakke, identiske moduler og frosset filmanifest. Krever lokal LibreOffice Writer; ingen ny Python-avhengighet.

## v0.3.2-a8 – praktisk rapportakseptanse

- Test søk på ID, delnavn og leverandør med flere profiler; hent tidligere
  full-ID én gang, fyll inn manglende navn/leverandør, Husk. Lokal historikk
  må ikke endres ved profilvalg.
- Velg autorisert lokal depotlogo (PNG/JPEG); sjekk HTML, PDF og native
  Word, frosset eksport og at annen depotidentitet ikke arver logo.
- Test skjul/vis av parametere, mindre vindu og fullskjerm, modulvalg,
  alle tre headernivåer, kvittering med åpnehandlinger.
- Kontroller 2 samlevurderinger, 55 kildeposter og 1 uttrekksvurdering
  separat; gjenstående Arkade-sammendrag skal foreslås – ingen automatisk
  endring. Bekreft via eksisterende samlevurderingseditor.
- Retest KS, depot og intern, private markører, manifest og PDF E/G-lenker.
  Native Word/F9, sideflyt, logo og full test.bat står som akseptanse.

## v0.3.2-a7 – praktisk akseptanse RAP-13–27

- [ ] Eksporter KS, depot og intern pakke med og uten PDF E/Word; sjekk
  valgte og ikke-valgte fagposter i hver fil. Intern pakke deles ikke samlet.
- [ ] Åpne HTML-hovedrapport/vedlegg, innholdsankere, direkte PDF/Word og
  intern startside. Bekreft eksakt final guide/manifest og eksportstatus.
- [ ] Kontroller kort/middels/full, generelt systemnavn/leverandør/tekst,
  lokal historikk og Hent/Husk etter omstart og i annen jobb.
- [ ] Kontroller live beslutningsvarsel uten status-/lagringsendring.
- [ ] Kontroller PDF og Word stående/liggende, lange tabeller, sidetall,
  PDF-TOC, Word F9 og diagramredigering; full Windows test.bat.

## v0.3.2-a6 – RAP-akseptanse

- [ ] Bruk samme Work og lag KS og depot med A–D, PDF med/uten E og Word.
- [ ] Verifiser 98 kildeposter, 55 vurderinger dersom uendret, separat 19+1 og 35.
- [ ] Samlet vurdering og faktisk status først, kontrollvarsel beholdt.
- [ ] Kontroller PUID-grupper, fysisk inventar (dersom eksakt A210), perioder og aktiv arkivdel.
- [ ] Hent/husk systembeskrivelse med eksplisitt profil; verifiser ingen automatisk kryssbruk.
- [ ] PDF-sideflyt, TOC, G-referanser og diagramlegende; Word åpning, F9 og rediger diagramdata.
- [ ] Sjekk HTML-lenker i ny fane, rapport-ID, manifest, eksakte eksportfiler, full test.bat.

## v0.3.2-a5 – praktisk rapporttest

- [ ] Gjenta eldre 35-pulje: bekreft gjenstående Arkade-post, kontroller at
  opprinnelige vurderinger er uendret; retest begge omfang.
- [ ] Velg KS og depot hver for seg; se hovedvurdering, mottaker,
  systembeskrivelse, varsel ved mulig motstrid og A–D øverst.
- [ ] Bekreft PDF med og uten E (alle kildeposter), bokmerker og sidetall;
  Word TOC oppdateres i Word, overskrifter ved sideskift.
- [ ] Kontroller valgte/ikke valgte merknader i begge mottakerpakker, åpne
  faktiske filer, verifiser eksakt eksport og kjør full test.bat.

## v0.3.2-a4 – praktisk Windows-akseptanse

- [ ] Trinn 6: marker ferdig gruppe, les fellesmerknaden direkte, dra vertikal splitter,
  filter Alle / kommenterte / ikke ferdig; standard strukturrekkefølge 1–9.
- [ ] Gjenta 19+1 og 35+1 for hele uttrekket og entydig arkivdel; lagre gjenstående
  Arkade-sammendrag med uendret tidligere vurdering og sjekk tellinger.
- [ ] Dialog foran faktisk eier, fokus tilbake etter lagring/avbryt; trinn 6/7
  felles vindusgeometri. Maksimering og flerskjermstest.
- [ ] Depotdialog: les arkivdel uten å miste begrunnelse; kontroller varsel ved
  motstridende status/tekst og behold historikk.
- [ ] Rapportvalg: depotvurdering og fellesmerknader i samme liste, separate KS/depot-valg.
- [ ] Lys rapportflate også med mørkt tema; PDF/Word valgfritt; alle HTML-vedlegg
  lenket øverst; eksportindikasjon, ferdigmelding og åpne eksportert rapport.
- [ ] Full test.bat og rapportgjennomgang i nettleser/PDF/Word for begge mottakere.

## v0.3.2-a2/a3 – struktur og perioder

- [ ] Trinn 6: velg nivå 2 og «Vurdert – ingen merknad …»; ingen
  forhåndsvalg, nivå og rader separat. Velg noen, lagre, gjenåpne og
  kontroller fremdrift, tidligere merknader og KS uendret.
- [ ] Kontroller dialog ved små/større skjermer, endre størrelse og
  maksimer/gjenopprett i samsvar med felles vinduspolicy.
- [ ] Trinn 5–7: kontroller arkivdeler med manglende deklarert slutt,
  nyere avsluttetDato og aktiv/avsluttet status; ikke utled datoer.
  Registrer periode for én arkivdel og verifiser at andre deler ikke
  arver år. Kontroller depotrapport/vedlegg B og D med/uten valgt
  periodevurdering.
- [ ] Test.bat på Windows og reelt workshopgrunnlag før a4.

## v0.3.2-a1 – samlet avviksvurdering (QA-06)

r04: vurderingsdialoger følger felles vinduspolicy (se nedenfor).
Samlet/individuell KS og struktur har justerbar splitter mellom evidens,
begrunnelse og eventuell historikk; lagring/avbryt på norsk.
- [ ] Native test: dra kant/hjørne, maksimer/gjenopprett, lukk/åpne med
  husket normal størrelse per rolle, laptop/ultrabred og blandet DPI.
  Kontroller eier uendret, tilgjengelige knapper og uendret KS-historikk.
  Gjenta for struktur, merknad, periode, depot og avanserte innganger.
  Korte bekreftelses-/feilmeldinger og fremdriftsdialoger er unntatt.

Implementert i delta i eksisterende trinn 6: «Vurder avvik samlet (n)»
med filter Ikke vurdert / Ikke ferdig vurdert / Alle, valgt arkivdel
eller hele uttrekket. Forhåndsvisning viser verifiserte totalsummer,
ferdige/avklaring/valgt/rest, eksakt revisjon og alle valgte medlems-ID-er
(maks 100). Samme editor og eksisterende statusvalg, obligatorisk merknad,
separate rapportvalg. Valgte hendelser lagres med felles pulje-ID;
ikke depotgodkjenning. Uentydig arkivdelkobling sperres for ordinære individuelle grupper; r03 samordner eksakt kildeavgrenset status-tema i heluttrekk uten å tilordne arkivdel. Behold tidligere
vurderinger, stopp og bekreft neste pulje. Mottakeravgrenset rapport
viser én merknad med medlemsantall og lenker fra enkeltfunn.

- [ ] r03: heluttrekk, 19 saksmapper + Arkade som kilde i ett tema;
  antall 19, én vurdering og rapportmerknad, 20 sporbare kildeposter.
  Fem workshoppar skal gi fem temaer. Ulike antall/verdier og flere
  tvetydige aggregater forblir separate; ikke utled objektidentitet.
- [ ] Native Qt: åpne gruppen med 20 treff / én vurdert, bekreft 19
  på én gang i heluttrekk, sjekk status/fremdrift etter retur og omstart.
- [ ] Retest valgt arkivdel, blandet status, filter, uentydig binding,
  >100, avbrudd, feil og restpulje, tema/DPI og begge arbeidsveier.
- [ ] Verifiser depot- og KS-rapport med ulike mottakervalg og
  A23-forhåndsvisning/eksport; tidligere individuell vurdering beholdes.
- [ ] a2 status uten kommentar og nivå/rader; a3 periodedatoer;
  a4 komplett vurderingslinje og harmonisert trinn 6/7-vindusopplevelse i Enkel Modus (neste/tilbake); a5 rapportforbedringer; a6 eldre Work; a7 sjekkliste; a8
  fast tegnforklaring og justerbare kolonner (eksisterende QA-01/02).

## a36 – kompakt diagram og merknadsarbeidsflate

Praktisk a36: søylene samlet seg til venstre, merknadspanelet arvet
globalt diagramvalg og ukjent KS ble tegnet som kategori. r02 retter
alle tre. Retest samme uttrekk med maksimert og smal flate, lokal
diagramoverstyring, KS før/etter eksplisitt verifisering.

Implementert. Native akseptanse: tre 1525-uttrekk, bred/lav og smal/høy,
mange kategorier, liten tekst/DPI, full hovertekst og eksakte tall.
Åpne merknader/depot, velg hele uttrekket og hver arkivdel; registrer
merknad, avvik og oppfølging, verifiser historikk, depotbeslutning og
retur/oppfriskning. Åpne faglige registreringer (trinn 7), kontroller
datert KS-øyeblikksbilde og publiser rapport med samme registrering.
Ingen ny indeks ved passiv visning; full KS-verifisering er eksplisitt.
Native Windows og full test.bat åpen.

## a35 – dynamisk uttrekksoversikt

### a35-r03

Implementert: diagram uten tabellrader, automatisk vertikal i bred/lav
flate, horisontal i smal/høy, overstyring med eget ikon per panel.
Native sjekk: dra skillelinjer, bytt preset, velg mange kategorier og
arkivdeler, bekreft rulling, full etikett ved hover, stablet/gruppert år,
null/ukjent, omfang, kombinasjonsvisning og lagrede preferanser.
Ikke verifisert med PySide6 her.

### a35-r02

Implementert: separate visningsikoner globalt og per panel, kompakte
stolper, tabell/diagram/kombinert, målefilter og PUID-stabel med legend.
Avskrivning og Noark-verdilister, fargekoding fra eksisterende registre.
Native Windows: sjekk ikonvalg, lagring, null/ukjent, lesbare kolonner,
store uttrekk, skjermbredde, PUID uten/med avstemt inventar, omfang og
valg av ulike målinger, ingen ny analyse. Årsgrafens tabellpreset kan
fortsatt skjule årspanelet. Kontrollutfall er ikke faglig godkjenning.


Implementert: ni innholdsknapper (tre eksisterende, seks nye), separate
layoutikonvalg, fokus og felles omfangsvelger. Ekstrapaneler i rader med
justerbare skillelinjer, lokal lagring per kombinasjon. På smale flater
én kolonne. Standard er uendret a34-innhold. Tabellvisning skjuler
årsdiagram; innholdsvalg av diagram går til Balansert. Test praktisk
med 1525_004–006 og større uttrekk: alle panelkombinasjoner, MAX/MIN,
smal skjerm, omfang med skjult arkivdeltabell, filter, sortering, bytte
mellom jobber, omstart, tilbakestilling og faglig navigasjon. Se også
eksisterende releaseport; ingen automatisk depotgodkjenning.

## a34 – praktisk a33-test (2026-12-17)

r06: Bruker bekrefter r05 kompakt topp; Mapper og Dok.beskr.
manglet i arkivdeltabellen. Supplert med begge, alle fire i detaljtekst.
Sjekk mot lagrede tall i 1525_004–006 og øvrige uttrekk.

r05: Bruker bekrefter r04-layoutene. Kompakt topp: én fast rad,
uttrekksvelger + Setup/Avansert, normalt ingen Legg til/Lagre.
Native verifisering: MAX/MIN, trinn 4–5, retur til 1–3, jobbbytte,
Startside/Avansert, ulagret/feilet lagring og 6–7-dialogretur.

r04: Praktisk r03 viste avkortede kolonner, ubrukelig smal graf i
Mange arkivdeler og lik Balansert/Årsfordeling. Fire ikonknapper,
pikselproporsjoner, minimumsbredder og native Qt kolonnefit implementert.
Native akseptanse på nytt; sjekk aktive ikoner, stor graf øverst,
lesbare navn/datoer og justering med musepekeren.

r03: Balansert, Mange arkivdeler, Årsfordeling og Tabellvisning,
valgfritt enkeltpanelfokus og kompakt topp. Test med mange arkivdeler,
lagret layout, nullstilling, størrelse/DPI og valgt arkivdel på Windows.
Sektordiagram/arealdiagram er ikke prioritert i denne rettingen.

Praktisk a34: grafen fungerte, men standardkolonner var avkortet og
handlingsraden lå under skjermkanten. r02 skiller brukerdrag fra automatiske
Qt-signaler og avgrenser rulling til sentralt evidensområde. Native akseptanse
inkluderer første åpning, jobbbytte, stor arkivdelliste og manuell bredde.

- [ ] BUG-01: verifiser ingen automatisk indeksdialog ved enkelt-/batchstart
  uten A270/A280, og riktig dialog ved minst ett valgt indekssteg.
- [ ] GUI-01/04: trinn 5 med lesbare kolonner, reset fra header, manuelle
  bredder og splitter, rulling ved mange arkivdeler; MIN/MAX og skriftzoom.
- [ ] GUI-02/03: grafiske nøkkeltall og handlingsikoner, fire stablede eller
  grupperte årsserier, valgbare nivåer, årstooltip og omfang ved radvalg.
  Kompakt layout benytter eksisterende periodeinngang. Målbildeparitet i
  andre trinn er fortsatt åpen.
- [ ] Kontrollutfall og kjøringsfullføring skal ikke forveksles; sjekk
  faktisk rapportfunn og DIAS-periodens forhold til arkivdelperioder.
- [ ] Fortsett faglige linjer, samlet vurdering, depotvurdering og rapport
  med alle tre testuttrekk. Ingen automatisk godkjenning.

## QA-12 – indeksstatus og Innsyn (v0.3.1-a33, 2026-12-17)

[Endringsforslag](DWM-ENDRINGSFORSLAG-INDEKSSTATUS-A270-A280.md) ·
[Målbilde 24](../design-reference/noark5/prinsippskisser/24-indeksstatus-og-klargjoring-mal.png).

- [ ] P0: Passiv åpning, restart og radvalg gir historisk status fra
  eksisterende observasjoner/kvitteringer eller forklarende ukjent.
  Ikke start tunge kontroller automatisk, også ved én manglende status.
- [ ] P0: Eksplisitt «Oppdater status alle» fullverifiserer; preflight
  bare valgte og nødvendige avhengigheter. Radvalg er ikke kjørevalg.
  Reell fremdrift, avbrudd, lukking, reservasjoner og kontrollpunkt.
- [ ] P0: Innsyn med bare metadata/objekter utløser ikke dokumentplan
  eller dokumentinventar. Ved fulltekstsøk behold faktisk nødvendig
  verifisering. Samme historisk/nyverifisert status i alle flater.
- [ ] P1: Én konsistent ferdigmelding; aktivt arbeid viser eksisterende
  reell fase/tider/signal. Fargekodet jobbtabell inkl. historikk og ukjent.
- [ ] P1: A270/A280 side ved side der bredden tillater det, ellers
  stablet. Vis objekter/verdier, behandlet, med tekst, gjenstående,
  separat verifisering og kjørefullføring. Proporsjonal dekningsstolpe
  og antall/prosent per kategori; tomt/ukjent inventar ikke falsk prosent.
- [ ] P1: Norsk terminologi, separat verifiserings-/kjøretidspunkt,
  sammenfoldbare detaljer og historikk, behold alle handlinger,
  forhåndskontroll/startmodus, kvitteringer, diagnostikk og Applogg.
- [ ] P2: Direkte «Vis N ekstraksjonsfeil…» for riktig rad/feilfilter;
  eksisterende nytt-forsøk-funksjon med eksplisitt valg, ikke automatikk.
- [ ] Test native Windows/Qt med gamle/store Work, flere jobber, tom
  og delvis historikk, annet Work, restart, lukk under arbeid, tema,
  blandet DPI, laptop/widescreen og begge modi. Følg T01–T12.
  P0 ferdig før kosmetisk redesign; QA-07 sluttakseptanse etter a33.

a33-delta implementerer historisk åpning, behovsstyrt A280,
statusfarger, to responsive paneler, dekningsstolpe, skjulte detaljer
og direkte feilfilter. Eksisterende status-, vindus- og
aktivitetskomponenter gjenbrukes. Punktene ovenfor beholdes som
praktiske akseptansepunkter (ikke påstand om manglende implementering).
Annen klient uten lokal observasjon får ukjent/historisk kjøremarkør;
eksplisitt kvitteringsvisning beholdes.

## QA-08–10 – tverrmodus og rapportakseptanse (plan 2026-12-16)

- Fra Avansert: registrer uttrekks-/arkivdelvurdering, relevant
  periode, KS og PUID. Gå til Enkel 5/6/7 og omvendt; vis samme
  omfang og aktuelle lagrede begrunnelser. Oppfrisk etter retur,
  ved gjenåpning og etter eksplisitt lagring. Ikke skjul feil som
  «ikke vurdert». Adskilt kildestatus og fagstatus; ikke auto-arv.
- Behold ekspertens direkte resultater/fil-/evidensinnsyn, begge
  arbeidsveier og Analyse. I kort avviksvei: arkiv/arkivdel/perioder,
  avvik, dokumenter ved behov og restpunkter; retur til faktisk
  foregående omfang. Ikke påtving ny sekvens eller ekstra vindu.
- Workshop: forhåndsvis faktisk rapportpakke, kontroller vurderinger,
  begrunnelser, avvik og vedlegg, eksport og gjenåpning. Sjekkliste
  tilgjengelig uten tvungen full gjennomføring. Test native Windows.
  QA-01/02 nedenfor består; kritisk funksjonell vindusfeil fremskyndes.

## QA-06 – gruppeavklaring (a32)

- [ ] I trinn 6, velg entydig arkivdel, Ikke vurdert og funngruppe
  med mer enn 100 forekomster. «Avklar neste pulje» viser 100 av
  totalt uvurderte, funn-ID-er, kilde-/test-/kategorigrunnlag,
  rapport/KS-revisjon og omfang. Ingen masseaksept.
- [ ] Avklar 100, gå tilbake eller åpne på nytt. Neste bekreftelse
  må kun omfatte hittil uvurderte. Kontroller tidligere individuelt
  vurderte funn, annen arkivdel og usikker kobling.
- [ ] Stopp etter pågående lagring; bekreftet delresultat, korrekt
  ny status og resterende funn. Prøv endret evidens/konkurrerende
  skriving og kontrollert feil. Ingen korrupte hendelsesfiler.
- [ ] Kontroller mottakerutvalg og A32/A33/rapport, stort Work,
  normal avslutning og native Windows. Ingen skjult masseaksept
  eller automatisk godkjenning av uttrekk.

## QA-05 – journal og periode (a31)

Implementert i trinn 6–7. Praktisk akseptanse gjenstår:
- [ ] Åpne Journaler og sammenheng i struktur- og avviksvei; kontroller
  lesbar status, tall, råmelding, kilde og SHA, også ved manglende kilde.
- [ ] Sammenhold like år med ulike eksakte datoer, ulike populasjoner,
  I02s lagrede utfall og Arkades egne N5.59/N5.60-meldinger. Ikke
  likestill resultatene som normative kontrollutfall.
- [ ] Bytt arkivdel, særlig to med lik tittel. Kontroller at hele
  uttrekkets journaler ikke vises som arkivdelstall.
- [ ] Kontroller eksakte datoer i periodematrisen mot årsserier og
  separat DIAS/arkivuttrekk. Dokumentobjektets forelderdato beholdes
  eksplisitt. Åpning av eldre Work skal ikke starte ny test.
- [ ] Kontroller store importfiler, avbrudd og retur i native Windows.

## QA-01–02 – vindu, tabeller og årsdiagram (planlagt a29/a30)

**a29 implementert i delta:** felles geometriberegning for
veiledet åpning i trinn 5–7 og sentrale underdialoger, separat lokal
normalstørrelse per skjermsignatur. Hovedgeometri fra trinn 1–4
gjenopprettes innen aktuell arbeidsflate; dialoger med høyere
innholdsminimum får rulleflate ved behov. Manuell maksimering
er fortsatt mulig, ikke standard for neste dialog. Eksisterende
tabellmekanisme beregner også bredde for alle numeriske rader;
trinn 5 bevarer splitter/sortering/valg ved oppfriskning og
trinn 7 har justerbare kolonner. Signerte koordinater gjenkjennes
i eksisterende geometriediagnostikk. Native Windows, blant annet
blandet DPI, liten skjerm og gjentatt retur, er fremdeles åpen
praktisk akseptanse. a30 implementerer QA-02 nedenfor.

### Felles vinduspolicy i Enkel modus

- Trinn 1–4 er geometrisk anker; trinn 5–7 åpnes på samme skjerm
  nær samme plassering, høyreforankret ved høyreplassert hovedvindu.
  Sentrale underdialoger tar utgangspunkt i eier. Ingen ubetinget
  maksimering eller gjenbruk av tidligere laptopmaksimering.
- Standardåpning: opptil 1600 logiske px bredde og 90 % av
  tilgjengelig skjermhøyde, avgrenset til faktisk arbeidsareal
  inkludert ramme/taskbar. Ikke maksimal brukerstyrt størrelse:
  manuell maksimering og større vindu skal fungere. Responsiv
  layout på mindre flater, ikke overdimensjonert minimumsstørrelse.
- Gjenbruk aktiv vindus-/settingspolicy. Ved skjermbytte/utkobling
  og blandet DPI: les aktuell QScreen, begrens geometri før Qt
  får gamle verdier. Retur beholder faktisk foregående plassering
  og tilstand.
- Forventet ufarlig geometrijustering kan klassifiseres som
  GUI-informasjon med teknisk logg beholdt. Ikke blanket-filtrer
  setGeometry-advarsler eller skjul reelle Qt-livssyklusfeil.
- Test laptop → ultrabred → laptop, hovedvindu oppe til høyre,
  normal/maksimert, gammel geometri, skjerm frakoblet, blandet DPI,
  zoom, negativ skjermkoordinat, alle innganger og gjentatt retur.
- Trinn 5 arkivstruktur/arkivdel: initial innholdstilpasset bredde,
  synlig helt tall, manuell justering og dobbeltklikk kolonneskille
  for innholdstilpasning. Behold splitter, brukertilpasning og
  sortering ved refresh. Test store tall, lange titler, flere
  arkivdeler, smal/høy DPI. Samme prinsipp for relevante øvrige tabeller.

### Årsdiagram

**a30 implementert i delta:** YearBarChart har egen horisontal
scrollbar og tegner kun synlige årssøyler i avgrenset plotområde.
Legende, skalerte aksetall og rutenett blir stående i viewport.
Aksebredden måles fra tall og aktuell font; skala beregnes fra
alle år for valgte serier, ikke bare synlige søyler. Tegnforklaring
og eksisterende kontroller brytes til flere rader, uten ny
diagrammotor. Alle fem serier, fargeidentiteter, null/ukjent,
tabell, summer og kildeverktøytips bevares. Gjenbruk i Analyse,
Resultatvisninger, faglig gjennomgang og kompatibel valideringsflate.
Automatiserte geometritester og native Qt-regresjoner lagt til;
praktisk kontroll med faktisk Windows, DPI og temaer gjenstår.

- Fast tegnforklaring og Y-akse mens år/søyler rulles horisontalt.
  Akse/rutenett skal stemme; serieidentitet og farge bevares ved
  av/på. Serievelgere og diagram/tabellvalg utenfor scrollareal,
  bryt til flere rader ved smal flate.
- Gjenbruk YearBarChart i Analyse, Resultatvisninger og Faglig
  gjennomgang. Ingen ny diagrammotor eller endring av tellinger.
- Test alle/få/ingen valgte serier, langt årsspenn, null/ukjent,
  store tall, 49-tommers skjerm, laptop, zoom/DPI og temaer.
  Forklaring og akse synlig ved start, midt og slutt av rulling.
  Behold tabell og kildeverktøytips.

QA-03–07: praktisk kontroll etter [backlog](DWM-BACKLOG-CONSOLIDATED.md)
med store funnsett, A29, journalhull, gruppevurdering, retur og frosset
rapport. Native Windows-akseptanse er åpen.

## v0.3.1-a23 – PUID og periode

Akseptanse: åpne PUID fra trinn 5/6 med gyldig A29 (og frakoblet
Source), uten A29 (avslå / bekreft klargjøring), endret eller manglende
evidens; statistikk er ikke MIN/MAX. Etter klargjøring skal MIN/MAX,
enkeltfiler, klassifisering, supplert formatoversikt og kopiering virke.
Kontroller A265 i nye profiler. Trinn 5 periodeinngang, trinn 6 diagram og
start/slutt-matrise, dobbeltklikk til eksakt arkivdel, eksisterende
vurderingsdialog og A33 i trinn 7. Kontroller ukjente/doble ID-er, hull,
forelderdato, retur, lesbarhet på bredskjerm og mindre skjerm.
Native Windows-akseptanse er åpen.

## GUI – produksjonslinje og arbeidsbenk (masterplan)

MP-01–08 i [backlog](DWM-BACKLOG-CONSOLIDATED.md), [målbilder](../design-reference/noark5/PRODUKSJONSLINJE-OG-FAGLIG-GJENNOMGANG.md).
a12: dobbeltklikk fra venstre tabell i trinn 5 åpner nivå 1–8 eller eksisterende
PUID (9). Enkeltklikk er markering, navigasjon er lesende; behold høyre
arkivdelsvalg, ny start og Fortsett. Test begge kolonner, alle ni nivåer,
ukjente/endrede data og ren retur. a13 levert i delta: fast strukturmeny 0–9, nivåtilpasset Helhetsoversikt,
Måleverdier (alle), eksisterende Analyse direkte fra trinn 5/6; Enter i trinn 5.
Gjenstår native akseptanse mot målbilder 14/16, vindusretur, omfang,
lesbarhet, skjerm/DPI og tastatur (videre tabeller).
a14 levert i delta: gruppert kildegrad, treff/total og statusantall, egen
prioritert rekkefølge, automatisk videre som valg, gruppeavklaring med
eksakt arkivdel og maks 20 nye funn. Faglig fremdrift uten kravdekning.
Analyse har KS-inngang; Fortsett viser rapportbundet sist lagret posisjon
med verifisering ved åpning. Windows: gjennomfør målbildet 15,
tastatur, sidegrenser, delvis feil, bytt jobb/rapport og verifiser retur.
a15 levert i delta: Periode og år og Journaler og sammenheng i trinn 6,
valg av rad viser separate dateringsgrunnlag og SHA; direkte Analyse og
kontrollmatrise alle nivåer. Windows: prøv hele uttrekk og arkivdel,
ulik deklarert/observert periode, manglende serier og retur.
a16 levert i delta: trinn 7 fra trinn 5 og 6, gjenbruk A33-status,
restpunkter og eksplisitt beslutning; rapportvalg/frosset forhåndsvisning for
hele uttrekket (ny innstilling registreres fortsatt i KS-arbeidsflaten).
Periode og antall: velg diagram, tabell eller begge; separate datofelt,
serievalg, sum registrerte år og kildevisning. Akseptanse: målbildet 17,
omfang, klikk/retur, full rapport, store uttrekk, DPI og avbrudd.
a17: kompakt trinn 7 med full status som valg, separat KS-/depotstatus,
eksakt omfang uten fallback ved skjuling, filtrert inngang til sperrede
poster og sjekkliste, dokumentobjekt/filreferanser og sum i diagrammodus.
Trinn 7 avventer ferdigsignal ved lukking; trinn 6/7 frigjøres etter modal retur.
Samme A33-tabell, eksisterende registre og rapportprosess. Ingen ny kontroll.

a18: praktisk skjermgjennomgang 0–9. Start 0. Oversikt, Fortsett beholder
revisjonsbundet posisjon; fra Dokumentfil videre til trinn 7. Bredere
Tema/Verdi, verktøytips, dobbeltklikk på aktivt nivå åpner spesialist (avventer pågående nivåinnlasting),
dobbeltklikk målerad viser kilde og tilgjengelig avgrenset detalj.
Arkivdel viser medium/status/periode og antall i detalj;
klassifikasjonssystemer utforskes via eksisterende objektindeks.
Beskrivende andeler, samme målegrunnlag, full liste beholdes.
PUID-versjon og separate identifikasjonskategorier, bildegruppe PNG/GIF;
ingen endring av formatpolicy. Historiske journalstatustall beholdes,
ny strømmetelling av tomt tekstfelt er rettet.

- [ ] a18 native: sjekk start/Fortsett, dobbeltklikk aktivt nivå 1–9,
  nivå 9 → 7, tabellbredder og detaljer, andeler for klasse/mappe/
  registrering/dokumentbeskrivelse, formatversjon i MIN/MAX og sidegrenser.
- [ ] a18: avstem eldre C20-evidens mot originalen; eventuell ny kontroll
  må bestilles eksplisitt. Ukjente klassifikasjonssystemmålinger
  skal ikke erstattes med totaltallet; full objektnavigasjon via indeks.
- [x] a19-delta: direkte nivå-/måleradvurdering med statuskolonne og
  egen fremdrift, historikk, påkrevd begrunnelse og Lagre/neste.
  Objekt-/egenskapseditor bruker samme statusvalg; KS beholdes.
- [ ] a19 native: gjør en nivåvurdering, måleradvurdering fra begge
  tabeller og objekt-/egenskapsvurdering; avbryt og rediger; verifiser
  historikk, gjenåpning og omfangsbytte, uendret KS og tidligere
  merknader, sperre ved endret rapport/kilde, 9 → 7 etter lagring.
  Ikke-kildebundne rader har forklaring og nivåvurdering som alternativ.
  Periode/antall og Journaler/sammenheng er fortsatt lesende temafaner.
- [x] a20-delta: frosset rapport med aktuelle strukturvurderinger, status,
  kilde og begrunnelse, separat fra KS. Trinn 7 har åpne/sperrede restpunkter.
- [x] a20-r02: Forrige/Neste, nivåbytte, Fortsett og retur bruker samme
  profiltilpassede kontrastfarge i Qt. Skoggrønn = blå. Lagre og neste
  er egen lagringshandling. Ordinære knapper følger tema; rød reservert
  destruktive handlinger. Eksplisitte roller, også i PUID MIN/MAX,
  objektinnsyn, KS, metadata, fil-/PDF-/XML-visning, analyse og rapport.
  Valgt trinn beholder markeringen uten økt skriftbredde. Ved profilbytte
  oppdateres også allerede åpne knapper. Farge er tillegg til tekst.
- [ ] a20 native: lag vurdering på nivå, rad og objekt, rediger én, velg
  KS/depot separat i rapportkatalogen, sjekk forhåndsvisning/eksport,
  kildeendring, sperrer, omfang og historikk. Kontroller knappene i
  lyst/mørkt/depot-tema, fokus, deaktivert tilstand og DPI.
  a21 siste planlagte sluttport. a20 Windows-test 6 292 uten feil; skjermene
  bekrefter symmetrisk navigasjonsfarge, ikke komplett faglig akseptanse.
- [x] a21-delta: PUID og dokumentreferanser, objektinnsyn, Analyse og
  sentrale returknapper utheves som navigasjon. Trinn 7 fra trinn 6:
  «Tilbake til faglig gjennomgang»; direkte fra trinn 5:
  «Tilbake til uttrekksoversikt». Fra restpunkt i trinn 7 tilbake til
  samlet vurdering. PUID fra trinn 5 returnerer til uttrekksoversikt.
  Avbryt lesing beholder ordinær handling, lagring egen handlingsrolle.
- [ ] a21 native: test begge innganger til trinn 7, returknapp og X,
  også under innlasting. Åpne PUID og dokumentreferanser fra nivå 9/8,
  naviger tilbake til uendret nivå/omfang, bytt profil og kjør full
  akseptansematrise nedenfor. Test-Work med egne syntetiske vurderinger:
  nivå/rad/objekt/KS, gjenåpning, historikk, restpunkter, depotbeslutning
  og separate rapportmottakere; verifiser eksakt forhåndsvisning/eksport.
  Syntetisk A21-regresjon er ikke dokumentasjon av native akseptanse.
- [x] a21-r02: ordinær Utforsk objekter, Dokumentreferanser og Analyse; footer
  trinn 7 ordinær snarvei i strukturveien, PUID MIN/MAX og reell
  navigasjon/retur i kontrastfarge. Objektutforskeren viser eksakt objekttype
  og har selvstendig Forrige/Neste objektnivå i valgt omfang; tom klasse
  sperrer ikke globalt nivåbytte. Ingen overgang til annet nivå ved tom liste.
- [ ] a21-r02 native: åpne direkte fra Klasse, Mappe, Registrering,
  Dokumentbeskrivelse og Dokumentobjekt i trinn 6. Dobbeltklikk klasse med
  barn og gå tilbake; tom klasse → Neste objektnivå; sjekk omfang, filter,
  side og tomt resultat. Hvis rapporten viser objekter som indeksen ikke
  viser, dokumenter indeksstatus; prøv eksplisitt ny objektindeks (kun Work).
  Gjenta PUID MIN/MAX og vurder kontrast i andre profiler.

### MP-13 – trinn 7 mot målbildet (a22)

Se [masterplanstatus](../design-reference/noark5/MASTERPLAN-STATUS-OG-SLUTTAKSEPTANSE.md). Implementert i delta: helhetsvalg, ni temaer, lagret konklusjon,
eksakt A33-filter for funn uten sikker arkivdel, eksisterende KS-editor
og uendrede beslutnings-/rapportsperrer.

- [ ] Native: bytt tema og omfang, filtrer/sorter arkivdeltabellen, velg
  Hele uttrekket eller Uten sikker arkivdel eksplisitt, og kontroller
  at passiv oppdatering ikke bytter omfang.
- [ ] Åpne uavklart KS-restpunkt, kontroller gruppetotal mot A33, åpne
  enkeltfunn, lagre og gå videre, returner til samme restpunkt og les
  oppdatert status/historikk. Endret rapport/indeks skal sperres.
- [ ] Konklusjon: kontroller begrunnelse, formell myndighet, journalreferanse
  og vilkår; arkivdelvedtak og heluttrekksrapport sperres i uavklart omfang.
  Gjennomfør eksisterende mottakervalg og forhåndsvisning/eksport.
- [ ] Visuell praktisk akseptanse mot målbildet 17 og full test.bat.
  Ingen påstand om godkjenning før faktisk akseptanse.

### MP-08 – akseptansematrise før v0.3.1

Status **åpen** = native kontroll gjenstår; testkode eller tidligere
fulltest er ikke erstatning for praktisk akseptanse. Bruk test-Work ved
skriving; dokumenter resultat i eksisterende test-/QA-prosess, ikke
arkivdata eller lokale stier i repo.

| Kontroll | Forventet resultat | Status |
| --- | --- | --- |
| Trinn 1–5, ny og tidligere Work | Eksakt jobb, teknisk status, ingen ny kontroll ved åpning. Trinn 5 dobbeltklikk/Enter alle nivåer. | Åpen |
| Trinn 6, målbildet 14/16 | Neste fra uttrekksoversikt → 0. Oversikt → Arkiv; Fortsett eksplisitt og rapportbundet; begge veier og helhetsoversikt/måleverdier. | Åpen |
| Trinn 6, målbildet 15 | KS-kildegrad, filter/uavhengig total, fremdrift, individuell vurdering, gruppeavklaring og retur. | Åpen |
| Periode og antall | Diagram/tabell/begge, serier og sum også i diagram, null/ukjent, separat forelderdato og journalfiler, arkivdelbytte uten arv. | Åpen |
| Trinn 7, målbildet 17 | Kompakt visning/full tabell; dobbeltklikk omfang og restpunkt; tydelig teknisk status, KS, sjekkliste og beslutning separat. | Åpen |
| Omfangsvern trinn 7 | Velg arkivdel A, filtrer til B; ingen valgt rad eller aktive beslutningsknapper; fjern filter og A gjenvelges. Velg B uttrykkelig. Uavklart identitet sperrer beslutning. | Åpen |
| Retur / rapport | Sperrede registreringer og sjekkliste viser riktig filter. Dokumentreferanser går til nivå 8, formater nivå 9. Eksakt rapport/Work, retur med oppdatert status, frosset rapport, eksplisitt depotvalg. | Åpen |
| Store uttrekk / eldre register | A29/PUID, avbrutt innlasting, manglende evidens, selektiv klargjøring og ingen ny test uten godkjenning. | Åpen |
| To jobber, endret rapport | Ingen krysskobling eller arvet beslutning; endret revisjon sperrer handling. | Åpen |
| GUI / livssyklus | Laptop og bredskjerm, 100/150/200 % DPI; splitter, tabeller, avbrudd, gjentatt åpning/lukking og ren gjenstart. | Åpen |
| Release | Full test.bat uten feil på kandidat og på v0.3.1; statiske porter, dokumentasjon og separat releasebeslutning. | Åpen |

Rett avvik i nye alpha-inkrementer ved behov. Ikke marker MP-08 ferdig
før akseptansematrisen er gjennomgått og nødvendige tester er grønne.


## GUI – faglig gjennomgang a11

Se FR-01–06 i [backlog](DWM-BACKLOG-CONSOLIDATED.md). Trinn 6 eier
struktursekvensen; PUID er en spesialist for Dokumentfil, ikke en ny
struktursekvens. Neste og 6. Faglig gjennomgang starter på 0. Oversikt (a18 erstatter a11) for hele
uttrekket, uavhengig av tidligere valg. «Fortsett faglig gjennomgang»
i trinn 5 gjenopptar sist lagrede, revisjonsbundne navigasjonsposisjon.
«Tilbake til faglig gjennomgang» skal beholde startnivå,
omfang, tema og funnvalg. Dokumentreferanser åpnes fra Dokumentobjekt.
MIN/MAX og det etablerte DWM-layoutsystemet beholdes, ferdig fremdrift
skjules. Praktisk akseptanse: stor jobb, gjentatt åpning, X/lukk/retur,
min/max, dropdown på ultrabred skjerm, avbrudd og gjenstart. Ingen
målt Windows-ytelse eller bekreftet løst native feil før utprøving.

## GUI – etterarbeid og klargjøring (a10, delvis implementert)

A10 viser A265-historikk i trinn 4 og eksakt A210-grunnlag i trinn 6.
Felles statusmodell og praktisk GUI-akseptanse gjenstår. Se EW-02/04/06/07 i [backlog](DWM-BACKLOG-CONSOLIDATED.md) og
[gjeldende roadmap](../TODO-ROADMAP.md).

- Trinn 4: vis teknisk kjørestatus og klargjøringsstatus separat. Klikk til
  eksisterende indeksstatus/klargjøring og aktuelle arbeidsflater. Gjenbruk
  statusvisningen, ikke opprett en parallell oversikt uten begrunnelse.
- Trinn 6: dokumentreferanser viser lagret Arkade-kontroll først; A29 viser
  avstemming separat. PUID beholder eksisterende MIN/MAX, venstre filter i
  MAX, KS, kopiering, merknader og valgt omfang. Vis tilgjengelig statistikk
  mens verifisering pågår; ikke vis en uforklart tom tabell.
- Kun faktisk arbeid som tar tid eller bruker ressurser krever særskilt
  bekreftelse. For ny kontroll kan godkjent kjøreplan dekke etterarbeidet.
  Forklar hvilke data leses, hva bygges og hva ikke kjøres på nytt.
- Bruk eksisterende aktivitetsvisning med fase, medgått tid, avbryt,
  tydelig sluttstatus og tilgjengelig logg. Maksimerbare vinduer,
  skalerbare paneler/scrollbars og husket visning beholdes.
- Bytte jobb/omfang under arbeid må ikke vise resultat på feil jobb.
  Lukking under arbeid, gjenstart og tidligere avslutningsfeil testes.
  Applogg er klientdiagnostikk, ikke avvik i arkivet.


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

**Videre plan (oppdatert):** Se [gjeldende roadmap](../TODO-ROADMAP.md).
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

- **a7-r04:** Skalerbart avslutningsvarsel og Applogg med autojustert,
  flyttbar vertikal splitter; fire Qt-filtre og deres timere frakobles
  ved faktisk avslutning. Implementert; native Windows-akseptanse gjenstår.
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

### Historisk plan a6–a10 (erstattet av gjeldende roadmap)

- a6: Faglig arbeidsflate med to veier og sidevis vurdering av eksisterende KS-funn.
- a7: Dokumentkjede, filreferanser, formatprofil og versjonsbundet krav-/dekningmatrise.
- a8: Objektstruktur, typer, metadata, statuser og referanseintegritet.
- a9: Perioder, journaler, avskrivning, skjerming og endringslogg.
- a10: Samlet faglig vurdering, dekning, KS og rapporter i trinn 7.

## Integrert avviksvisning – v0.3.1-a4

- Implementert: kildeposttall i inngangsoversikt og nivåvalg, filter per nivå,
  alle-hovedområder-valg, A29 som separat observasjonsgruppe, direkte KS-vurdering.
- Gjenstår: Windows-akseptanse av navigasjon, eksisterende Arkade-import,
  vurderingslagring og oppdatering, storindeksytelse, skjerm/DPI og kolonnevalg.

## Dokumentreferanser – v0.3.1-a3 (2026-12-14)

- Ny knapp Dokumentreferanser på 0/8/9 med filtrering, paging, XML-kontekst
  og vanlig manuell KS-registrering. Gjenstår native Windows-akseptanse,
  inkludert store registre, arkivdelvalg og visning av registrerte funn i KS.

## Jobbliste og A280 – v0.3.1-a2 (2026-12-14)

- [x] Fast «Åpne jobbliste…» i Enkel modus, også i Source, Work
  og Kjøring; samme åpnehandling som Oversikt.
- [x] Live feil/gjenstående, siste rapporterte varige tellere separat
  fra historisk preflight; feildekning og nytt forsøk via Dokumentstatus.
- [ ] Windows: synlighet på alle trinn med skalering, sperring under
  kjøring, praktisk A280-feil/gjenopptakelse og verifisert dekning
  etter nytt forsøk. Årsaken til faktisk klientfeil må undersøkes lokalt.

## A280-kontrollpunkt – v0.3.1-a1 (2026-12-14)

- [x] Skill hovedjobbens kjøremarkør fra verifisert A280-kontrollpunkt;
  vis kumulativ dekning, gjenstående, revisjon og sperre ved avvik.
- [ ] Praktisk Windows-test: åpne eksisterende jobbliste, kun lesende
  status, A280-preflight, fortsett kumulativt, avbryt og gjenåpne.
  Verifiser også Applogg og A270 uendret.

## Releaseovergang v0.3.0 (2026-12-14)

- [x] Samle a1–a35 i ordinær release med uendret funksjonalitet ved
  selve versjonsbyttet. Se [releasenotater](../RELEASE-v0.3.0.md).
- [ ] Full `test.bat` på sluttversjon og praktisk Windows-akseptanse.
  Utestående punkter nedenfor videreføres uten automatisk lukking.

## Indeksdialog og feildiagnostikk – v0.3.0-a35 (2026-12-14)

- [x] Rett konkret window()-kollisjon, synlig markert jobb og loggfilter
  for eksakt kvitteringsforsøk. Ingen endring av indeksvalg.
- [x] Lokal strukturert stack/årsakskjede, fasetider, teknisk råhendelse
  og skjermet forhåndsvist standardeksport; syntetiske markørtester.
- [ ] Native Windows-akseptanse: ingen avkryssing, les/lukk/gjenåpne,
  avbrudd under I/O og flervalgsbinding; observer A280 alene etter preflight.
  Felles diagnostikk og global retensjon utenfor kvitteringsflyten gjenstår.

## Indekskvitteringer og Applogg – v0.3.0-a34 (2026-12-13)

- [x] Synlig klikkrespons, forklaring ved sperre og konkret feilmelding ved
  import, oppstart, prosess- eller svarfeil. Et åpent undervindu hentes frem
  ved klikk på sperret opphav. Ingen stille retur uten status.
- [x] Applogg i Vis/hovedverktøylinje og indeks-/lesevindu; sistnevnte
  åpner med operasjonsfilter INDEX_RECEIPTS. Lokal logg uten Work-oppslag.
- [ ] Praktisk Windows-test: faktisk knappetrykk, synlig lesedialog,
  feilmelding, åpne applogg, gjentatt åpning/lukking og A280-preflight.
  Den konkrete årsaken til a33s rapporterte manglende klikkrespons er ikke
  bekreftet. Native Qt-regresjoner må kjøres der.

## Responsiv indekskvittering – v0.3.0-a33 (2026-12-13)

- [x] Isolert historisk A270-kvitteringsleser, avgrensede Work-oppslag,
  lesefaser, feilårsaker og nøytral status ved manglende målt fremdrift.
- [x] Avbryt/X stopper kun leserprosessen og avventer faktisk avslutning
  uten å avslutte hovedvinduet. Behold preflight, avkrysning og historikk.
- [ ] Praktisk Windows/SMB: kvittering på eksisterende A270, gjentatt
  åpning/lukking, treg I/O før og etter signal, QHeaderView, A280-start
  og avbrudd/fortsettelse. Faktisk rotårsak til tidligere treghet
  ikke bekreftet; native regresjoner må kjøres på testklient.


## Observerbart indeksarbeid – v0.3.0-a32 (2026-12-13)

- [x] Egen preflight-arbeider med tidskort, fase, målt/ukjent total og
  arbeidersignaler; avbrudd ventende til faktisk avslutning. Radvalg
  tilgjengelig, kjørevalg låst mens arbeid pågår. Feil sperrer start til
  ny kontroll/nytt valg.
- [x] Historisk hurtigvisning ved gjenåpning, eksplisitt Oppdater status alle,
  A270 Metadatasøk / A280 Dokumentfulltekst, direkte Innsyn med verifisert
  grunnlag. Ressursanslag vises separat fra artefaktstatus og historikk.
- [x] Øktdiagnostikk fra siste 20 indeksoperasjoner i appøkten: aggregert
  fase/tid/måling/utfall, også avbrutt/feilet preflight uten kvittering.
  Eksport er lokal og uten fritekst, stier eller arkivverdier.
- [ ] Akseptanse Windows/SMB: lang A280 alene, avbrudd i alle faser, X,
  gjenåpning, feil, statusoppdatering, hovedmodusbytte, stor indeks,
  lite vindu, QHeaderView, reell endring og bevart historikk.
- [ ] Videre: felles statuskomponent i alle lange arbeidsflater,
  strukturert teknisk detaljtabell med ekspanderbare seksjoner,
  sikker kryptografisk verifikasjonscache dersom egnet.

## Indeksstatus og vinduslivssyklus – v0.3.0-a31 (2026-12-13)

- [x] Automatisk asynkron, lesende status ved åpning; radvalg er ikke
  avkryssing for etterarbeid. Ingen ny A270/A280 fra statuskontrollen.
- [x] Rapportér konkret endret jobbidentitet, Source, Work, plan,
  policy eller kontrollpunkt. Løpende fremdrift og autosave er ikke
  endret indeksgrunnlag. Skriveoperasjoner beholder sikkerhetskravene.
- [x] Sikre timer/header-livssyklus, avbrudd og lukking. Ny dialog
  får egen statusarbeider og egne observasjoner.
- [x] Se indeksdekning, lagret kjørestatus, målegrunnlag og historikk.
  Eksporter tillatte A270-diagnostikkfelt via lokal forhåndsvisning.
- [x] Vis faktisk gjenværende deljobber ved fortsettelse, ikke
  historisk total som ny kjøring.
- [ ] Praktisk Windows-test: eksisterende ferdig A270 uten A280,
  metadataoppslag, 10 åpninger/lukkinger og lukking under kontroll;
  begge hovedmoduser, flere jobber, layout og uendrede kontrollresultater.
- [ ] a32-kandidat: målte faser, projeksjonsdekning, korrekt kjent/ukjent
  total og ressursanslag; kontrollerte checkpoints der format støtter det.

## A270-status og diagnostikk – v0.3.0-a30 (2026-12-13)

- [x] Ved fortsettelse vis bare gjenstående plan, f.eks. A270.
  Ikke tilby konkurrerende endring av historisk plan.
- [x] Skill kjøremarkør for ordinære kontroller fra valgfrie indeksfaser.
  Vis feilet, avbrutt, ikke valgt/ikke startet og fullført; en passert
  kjøremarkør er ikke faglig godkjenning eller integritetsattest.
- [x] Målt rate ved ukjent total, medgått tid i kjørevisning.
  Forklar ulikt XML-omfang for inventar og indeks.
- [x] a31: knapp «Eksporter teknisk diagnostikk …» med lokal forhåndsvisning
  og eksplisitt lagringssted; bruk tillattfeltskjemaet fra a30.
- [ ] Windows/SMB-akseptanse på eksisterende feilet jobb, status,
  loggdetaljer, livstegn og stabil layout i begge hovedmoduser.

Midlertidig, levende arbeidsliste for kosmetikk, ergonomi, lesbarhet og
mindre navigasjonsfeil funnet under praktisk testing. Fast filsti slik at
nye punkter kan registreres og committes fortløpende uten nytt alpha-notat.
Startgrunnlag: v0.2.7-a44, 2026-12-04. Status her er en arbeidsliste, ikke
releasenotater eller en påstand om at alle tidligere punkter fortsatt feiler.

Faglig innhold, valideringsdekning, datakontrakter, faglige vurderinger og
rapportering følger [faglig kontroll og rapportering](../quality/NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md).
Feil i beregninger, evidens, lagring, jobbsikkerhet eller fagstatus er ikke
bare kosmetikk: eskaler dem til den relevante faglige planen eller
[konsolidert backlog](DWM-BACKLOG-CONSOLIDATED.md).


## Generelt GUI-prinsipp – dimensjonering og lesbarhet (GUI-057)

Gjelder **alle vinduer, dialoger, paneler og tabeller i DWM**, i både Enkel
og Avansert modus, inkludert MIN/MAX og fristilte vinduer.

- Ved første åpning skal vindu og paneler dimensjoneres etter faktisk
  innhold, tilgjengelig arbeidsområde og DPI, ikke ensartede kolonnebredder
  eller unødig stor tom flate. Bruk hensiktsmessige minimums- og maksimumsmål;
  ved få rader skal dialoghøyden være kompakt når øvrige kontroller tillater det.
- Beregn kolonnebredder ut fra overskrift og relevant innhold. Dato og
  klokkeslett skal vises fullstendig; tallkolonner skal være kompakte og
  høyrejusterte. Status- og identifikasjonskolonner skal være lesbare.
  Lange fritekst-/stikolonner får tilgjengelig restbredde; full verdi
  skal kunne leses via tooltip eller detaljvisning og kopieres ved behov.
- Tilpass ved åpning, endring av vindusstørrelse, DPI/skjerm og MIN/MAX
  uten å overstyre eksplisitte brukerjusteringer. Husk manuell geometri,
  splitterforhold og kolonnebredder lokalt per arbeidsflate; bruk trygge
  standardverdier hvis lagret størrelse ikke passer dagens skjerm.
  Tilby tilbakestilling til automatisk dimensjonering.
- Behold synlige viktige kontroller og nødvendig rulling på små skjermer.
  Radavhengige handlinger skal deaktiveres når valgt rad mangler
  aktuelt grunnlag, for eksempel «Åpne feilliste» ved manglende eller tom liste.
- Gjenbruk felles Qt-mekanismer; ingen endring i data, evidens eller
  funksjonskontrakter bare for å rette visning.

Akseptanse: test første åpning, få/mange/ingen rader, korte/lange verdier,
manuell justering, gjenåpning, DPI og små/store skjermer. Kontroller
særskilt at dato, antall, status og nødvendige knapper er lesbare.

## Arbeidsmåte

- Registrer ett kort punkt med stabil ID, dato, DWM-versjon, arbeidsflate,
  faktisk og ønsket oppførsel. Skjermbilde ved behov (ikke sensitivt innhold).
- Bruk `Åpen`, `Kontroller`, `Under arbeid`, `Rettet – test gjenstår` eller
  `Verifisert`. `Kontroller` betyr at en eldre observasjon må sjekkes i dagens
  versjon før det bestilles ny kode. Prioritet H/M/L gjelder brukerfriksjon.
- Oppdater denne filen etter behov, også som egen dokumentasjonscommit.
  Dokumentasjon alene gir ikke automatisk nytt programversjonsnummer.
- Ved verifisering: noter rettet versjon/commit og praktisk test. Flytt
  verifiserte punkter til avsluttede punkter. Ved senere opprydding kan
  de fjernes fra den midlertidige listen etter at endring og test er
  dokumentert i riktig kanonisk dokument/CHANGELOG; Git bevarer historikken.
- Behold de samme handlings- og datakontraktene i Enkel/Avansert. Ingen
  endring i Source eller Work bare for å rette visning.

## a14 – eksisterende jobber

- [ ] GUI-061: «Eksisterende jobber…» synlig også i tom Enkel jobbliste,
  samme handlinger i Avansert. Koble klientlokal stasjonsalias og åpne
  eksisterende liste på nytt; ikke kast ulagret oppsett.
- [ ] GUI-062: Hent enkeltjobb via Work/job.json, forhåndsvis UID/status,
  avvis duplikat, behold tidligere resultatgrunnlag. Test flere jobber,
  lagre/gjenåpne liste, faglig validering uten teknisk rekjøring.

## Åpne punkter og retest

| ID | Prioritet | Observasjon / ønsket forbedring | Status og grunnlag |
| --- | --- | --- | --- |
| GUI-001 | H | Enkel modus starter på steg 3 «Kontroller / kjør» ved åpning av ferdig jobb. Åpne normalt steg 4 «Oversikt»; bevar riktig steg for ny, ufullstendig, klar, pågående eller avbrutt jobb. Respekter senere manuell navigasjon. | Rettet – test gjenstår for øvrige jobbtilstander; a45, 2026-12-04: ferdig arbeidsjobb åpnet på Oversikt i Enkel modus. |
| GUI-002 | H | Uklare og overlappende navn «Avvik / KS / godkjenning…», «Se kontrollresultater…», «Analyse…», «Kvalitetssikring / rapport…». Standardiser fire innganger i begge modi: Analyse, Resultatvisninger, Kvalitetssikring, Kjøredetaljer. Resultatvisninger beholdes permanent; ikke bruk «Legacy» eller navn som signaliserer avvikling. Følg navneforslag i punkt 2.5 i faglig hoveddokument, med korrekt ruting og verktøytips. | Åpen, delvis rettet a45; 2026-12-04: fire hovedinnganger synlige og åpnet i Enkel, synlige i Avansert. Enkel Oversikt har fortsatt «Se kontrollresultater» og separat «Funnvurdering»; avklar plassering/ruting uten funksjonstap. a53 praktisk Oversikt viser fortsatt separat Funnvurdering og Se kontrollresultater under/ved de fire hovedinngangene; konsolidering uten funksjonstap gjenstår. Innsyn er egen brukeroppgave, ikke erstatning for disse fire. |
| GUI-003 | M | Avansert modus: venstre jobb-/arbeidsflytpanel var for smalt ved åpning på stor skjerm. Rimelig automatisk bredde uten å overstyre manuelt flyttet splitter; mindre skjermer skal fortsatt fungere. | Kontroller, observert a36; a37 forbedret automatisk panelbredde. |
| GUI-004 | M | Etter «Eget vindu» og «Fest til hovedvindu» for Kjøreløp/Kjørelogg: fordel ledig plass fornuftig; unngå unødvendig manuelt draging og bevar eksplisitte størrelser. | Kontroller, a36-observasjon; retest a44 før ny endring. |
| GUI-005 | M | Setup: flere faner/innstillinger gjorde vinduet for smalt. Startbredde må passe innhold, DPI og skjerm; husk manuell størrelse og tillat rulling på små skjermer. | Kontroller, a36-observasjon 2026-12-03; a37 utvidet Setup. |
| GUI-006 | M | Tilleggsdeljobb må vise riktig ID, f.eks. A140, ikke «[A???] A140 Tilleggsdeljobb». Historikkrad skal ikke bli kjørbar. | Kontroller, a36-observasjon; a37 rettet visnings-ID ifølge kode/endringslogg. |
| GUI-007 | M | Under ekstra A140/A210–A260-kjøring: vis aktiv jobb, aktiv deljobb og reell total-/deljobbfremdrift. Historisk 100 % for hovedkjøring er ikke pågående etterkontrolls fremdrift. Unngå «Workflow fullført» som eneste status under aktiv etterkontroll. | Kontroller, a36-observasjon; a38–a44 har status-/tidsforbedringer, verifiser faktisk live fremdrift ved en senere nødvendig etterkontroll. Ingen ny kjøring bare for kosmetisk sjekk. |
| GUI-008 | L | Tid: bruk lokal visning med korrekt tidssone (inkl. sommer/vintertid). Behold UTC i lagrede logger og marker ukjent historisk tidssone. | Kontroller, a45, 2026-12-04: historikktabell viser lokal tid, men «Tidligere kjøringer» viser UTC/ISO med +00:00. Vis lokal tid i valgdialogen, behold rå tidsstempel. |
| GUI-009 | L | Norske knapper og grammatikk: «Close» -> «Lukk», entall/flertall i etterjobbtekst, konsistente norske etiketter. | Kontroller, a36; a37 Dokumentavstemming har norsk Lukk. Se etter andre forekomster, ikke endre rå logg-/statuskoder. |
| GUI-010 | M | Analyse/Noark 5-kontroller: søk skal gi synlig respons og resultatantall; tydelig hva som søkes (egenskap, objekt, verdi, PUID) og valgt omfang. Enter, automatisk søk og tømming må være konsistente. | Kontroller, a36–a37; søk er utvidet. a46: søk c19 fungerer i Individuelle analyser, men ikke i Avstemming fordi C19 ikke har slik avstemming. Forklar valgt fanes søkeomfang og hvorfor et treff mangler; tilby navigasjon til aktuell analyse uten å skape en ny avstemming. Full verdifordeling og forekomstvisning er faglige punkter, ikke kosmetikk. a52: Enter i objektsøk åpnet feilaktig Velg Source (XML); fix2 er inkludert i a53 med native tastaturtest. Praktisk Enter-retest i alle tre søkefamilier gjenstår. a53: delvis dokumentfulltekstsøk fungerer, men tre separate søkevindu gir uklarhet (GUI-030). |
| GUI-011 | M | PUID-/objekt-/merknadstabeller: sorterbare tall/tekst, lesbare kolonner, MIN/MAX, merk/fjern alle, tydelig utvalg, nok plass til innhold på mindre skjermer. | Kontroller eksisterende a8/a9/a29/a37-støtte i a44 før ny GUI-endring. |
| GUI-012 | L | Små/store skjermer: dialoger på riktig skjerm, lagre vindusposisjon, sikre synlige knapper, tydelige splittere og kontrast i lys/mørk modus. Ikke tving størrelsen etter manuell endring. | Åpen, a45, 2026-12-04: Analyse åpnet over hovedvindu på widescreen; resultatfil-popup åpnet langt til venstre for Kjøredetaljer. Se GUI-017. Bunnknapper delvis skjult i flere maksimerte visninger; kontroller arbeidsområde/DPI/taskbar. |
| GUI-013 | M | Gjennomgå lange eller overlappende vindus-/knappenavn i Analyse, Resultatvisninger og KS. Foreslåtte navn nederst i Analyse: Arkivstruktur, Noark 5-nivåer, Standardtekster. Bruk korte funksjonsnavn og jobb/omfang i tittelen; for eksempel Faglig status, Sammenlign uttrekk og Funnvurdering. Bruk Faglige vurderinger som overordnet begrep, Samlingsvurdering, Vurder objekt og Med / uten faglig registrering; Merknad beholdes som én type. Ikke endre lagrede koder. Bevar alle fire hovedinnganger og spesialfunksjoner. Bruk verktøytips til utfyllende beskrivelse. Samordne innganger fremfor å legge nye knapper nederst; se GUI-025. | Åpen, a45, 2026-12-04: lange Analyse-knapper, MIN/MAX i inngangsnavn og Kommentarer/Merknader/Samlingsmerknad fortsatt synlige. «Samlet faglig status» og «Flerjobb-analyse» kan forkortes som foreslått. |
| GUI-014 | H | Standardiser bobleindikator og egen kolonne Faglig status i relevante tabeller på tvers av nivå 1–9, Arkivstruktur, Analyse, Resultatvisninger og KS. Gjenbruk a4-boblen (`💬 n`, `↳ 💬 n`); vis direkte og relaterte registreringer separat, korrekt antall og utilgjengelig grunnlag. Åpne vurderingshistorikk med klikk/tastatur, behold tilgang til ny vurdering uten boble og bruk tydelig tekst i tillegg til ikon/farge. | Åpen, a44, 2026-12-04; eksisterende a4-boble verifisert i kode. GUI-visning er ToDo, datakontrakt og utvidet faglig dekning følger hoveddokument punkt 6.4–6.5 og a45/a48/a50. |
| GUI-015 | H | Standardiser detaljnavigasjon i alle relevante jobb-, kjøre-, Analyse-, Resultatvisninger- og KS-flater: dobbeltklikk/Enter/synlig Detaljer-handling, kontekstmeny og tilbakeflyt. Prioriter jobb, planlagt deljobb og faktisk kjøring med eksakt logg/resultat. Ingen kjøring eller lagring via radaktivering. | Åpen, delvis rettet a45, 2026-12-04: Avansert valgt arbeidsjobb og planlagt deljobb åpner detaljer; logg åpnet via Logg. Brukeren avsluttet praktisk a45-test. Se [detaljnavigasjon og innsyn](../gui/DETALJNAVIGASJON-OG-INNSYN.md), NAV-01–54, og GUI-020. Ikke alle 54 punkter er testet. |
| GUI-016 | H | Felles XML-/JSON-/JSONL-/tekstviser, lesbar og rå visning, forekomstnavigasjon; Setup-valg av ekstern editor per filtype. Intern skrivebeskyttet visning som standard, eksplisitt åpning eksternt. | Åpen, a45, 2026-12-04: «Åpne lagret Arkade-kilde» åpnet ekstern editor. Se a48 og NAV-10/21/37/44. a48: første felles viser med intern originaltekst/struktur, kildeintegritet og eksplisitt editor-kopi implementert; se [felles detaljviser](../gui/XML-JSON-OG-FOREKOMSTINNSYN.md). Full Windows-/Qt-test, store filer og alle NAV-ruter gjenstår. |
| GUI-017 | M | Vinduer: velg ledig høyre/venstre side på samme skjerm når det er plass, ellers trygg overlapp. Huske manuell plassering/størrelse per arbeidsflate; gjenbruk bare når synlig og hensiktsmessig relativt til nærværende eier/skjerm. Underordnede dialoger plasseres relativt til nærmeste synlige foreldrevindu. Hovedvinduet skal lagre og gjenopprette separat størrelse, posisjon, skjerm og maksimering for Enkel og Avansert modus, både ved oppstart og modusbytte. Manuell størrelse skal respekteres, men begrenses til tilgjengelig arbeidsområde med vindusramme, oppgavelinje og DPI. Ved endret skjermoppsett brukes en synlig, passende reserveplassering; ikke skjul Qt-advarsler som løsning. | Åpen, a45, 2026-12-04; eksisterende `gui_qt/window_positions_v0114_a1.py` har sideplassering for Resultatvisninger/Kjøredetaljer/Kjørelogg, ikke Analyse, og separat geometri for registrert resultatviser. a46: QWindowsWindow::setGeometry-avvik på to skjermer etter oppstart/modusbytte; ønsket størrelse avviker fra faktisk geometri. Analyse kan også åpne delvis utenfor synlig område. a47: samme Qt-geometriadvarsel opptrer igjen på to skjermer; ikke løst av fix1 for metadata. Retest begge modi på ulike skjermer. Se a54. |
| GUI-018 | M | Analyse, Individuelle analyser og Resultatvisninger: faglig sammendrag først, UUID/hash/rapportsti som tekniske detaljer; norsk lesbar status/etiketter, klikkbare vurderingspunkter, tydelige filnavn/typer og automatisk kolonnebredde uten å overstyre manuell bredde. Behold lesbar og rå visning, alle faner og spesialfunksjoner. | Åpen, a45, 2026-12-04; skjermbilder av Oversikt, PRONOM, Arkade-dekning, Depotrapporter og Evidensfiler. a46: tekniske målefeltnavn, rå JSON, SHA-256 og kildebegrensninger dominerer. Se GUI-023 og a47/a48/a54. |
| GUI-019 | H | Depotvurdering: ved filter uten treff skal tidligere valgte arkivdels detaljer tømmes eller tydelig merkes som ikke valgt; handlinger som krever radvalg deaktiveres. Kontroller tilsvarende i andre tabeller. | Åpen, a45, 2026-12-04: ingen treff ved «Faglig vurderte» og «Manglende eller usikkert grunnlag», men tidligere arkivdels detaljer forble synlige. Årsak og faktisk handlingssperre ikke verifisert. |
| GUI-020 | H | Jobb-/deljobb-/kjøringsdetaljer: lesbart sammendrag først med A-ID, lokal tid, status, omfang, antall, relevante avvik og eksplisitte Logg/Resultater. Ved én kjøring gå direkte til detaljene, flere kjøringer vis tydelig valg, ingen vis plan. Ikke krev resultatfilvalg før sammendrag; bruk intern detaljviser ved behov. «Fullført: True» -> norsk status. | Åpen, a45, 2026-12-04: dobbeltklikk og logg fungerer, men A210 krevde filvalg og A150 med én kjøring krevde ekstra kjøringsvalg. Se NAV-02–06 og a48. a48: lesbart sammendrag før filvalg, direkte detalj ved én kjøring og lokal tid ved flere implementert; historisk logg beholdes, verifisering av alle historiske bytes gjenstår. |
| GUI-021 | H | KS: tydelig aktiv arbeidsfase, fremdrift, neste handling og hva som gjenstår; tydelig rapportforhåndsvisning og kort veiledning for rapportutkast. Ikke tving rekkefølge eller lagre automatisk. | Åpen, a45, 2026-12-04; selv erfaren Noark 5-bruker mistet oversikt. Faglig prosess følger konsolidert backlog, a50–a54. a50: aktiv fase, neste handling, direkte vurdert/ikke vurdert og krever avklaring fra komplett A12-indeks; DAKM-oppslag i Veiledet KS ved dokumentert M-ID og versjon. Praktisk test og full rapportprosess gjenstår. a51: tydelig mottaker for forhåndsvisning, veiledning for rapportinnholdsvalg/innstilling/utkast, ugyldiggjøring av eldre forhåndsvisning ved endrede valg og lokal delingsoversikt per mottaker. Praktisk akseptanse gjenstår. |
| GUI-022 | H | Felles valg av panelorientering i relevante arbeidsflater: «Detaljer under» (resultat øverst, verdi/detaljer nederst) og «Detaljer til høyre» (resultat til venstre, verdi/detaljer til høyre). Begge med drabar splitter, passende minstestørrelse, lokal lagring av orientering og splitterforhold per arbeidsflate (og per orientering), og tilbakestilling til standard. Bevar aktiv rad, filter, sortering og detaljinnhold ved bytte. Respekter skjermbredde; ikke tving ny størrelse etter manuell justering. Gjenbruk felles Qt-mekanisme uten å erstatte eksisterende docks eller lage ny analysemotor. Setup skal tilby «Siste brukte» (standard), «Detaljer under» og «Detaljer til høyre» som oppstartsvalg for relevante arbeidsflater. Lokalt valg skal fortsatt være mulig; lagre siste orientering og forhold per arbeidsflate/orientering. Fast Setup-valg styrer utgangspunktet ved åpning, ikke en tvungen endring av åpne vinduer. | Åpen, a46, 2026-12-04: brukeren ønsker selv å velge delrammenes plassering. Individuelle analyser har fast topp/bunn. Tidligere backlog om vertikale/horisontale paneler utvides eksplisitt til valgfri orientering i hele DWM. a47: Metadata og verdier har praktisk verifisert bytte mellom høyre og under, samt visning for flere arbeidsjobber. Koden lagrer orientering og forhold lokalt per arbeidsflate; gjenoppretting etter full omstart er ikke uttrykkelig dokumentert. Viderefør i detaljviseren a48, felles Setup-valg og bred konsolidering a54. a48: felles Setup-standard og detaljviser gjenbruker orienteringsmekanismen; bred GUI-paritet og praktisk retest gjenstår. a52-fix1: bruker ønsker horisontal drabar splitter mellom etterarbeidsjobbliste og resultatfelt. a53 implementerer splitter med lokal lagring; retest etter omstart gjenstår. Fulltekst-vinduet har praktisk synlig splitter; øvrig felles orientering og forhold gjenstår. |
| GUI-023 | H | Individuelle analyser: vis faglig navn, omfang, måleverdi og forståelig status først. Norske visningsnavn for målefelt, men bevar og gjør teknisk ID søkbar. Vis verdifordeling som lesbar tabell, ikke bare antall felt eller rå JSON; fremhev faktisk resultat og eventuelt avvik. Kilde, SHA-256, rå JSON og utfyllende begrensninger flyttes til tilgjengelige tekniske detaljer, uten å skjule vesentlige forbehold. Skill teststatus, tilgjengelighet, dekningsstatus, avstemming og faglig vurdering. | Åpen, a46, 2026-12-04: bruker mister oversikt i tabell med mange målefelt. C19 finnes ved søk i Individuelle analyser og viser lagret resultat; C19 finnes ikke i Avstemming. A47: norske etiketter for prioriterte målefelt, lesbart resultat først og tekniske detaljer via eget valg; ny sidevis verdifordeling. Ukjente feltnavn beholdes; øvrig presentasjon og full detaljviser gjenstår a48/a54. Praktisk verifikasjon gjenstår. |
| GUI-024 | M | Metadata og verdier: behold valgt egenskap når omfang/arkivdel eller filter endres hvis den fortsatt finnes; ellers velg første synlige rad og vis tilhørende verdier automatisk. Ved null treff, tøm detaljene og sperr radavhengige handlinger. Skjul Forrige/Neste for hver tabell når alle treff får plass på én side; behold treffantall. Ved flere sider skal knappene være tydelig merket som sidenavigasjon, ikke valg av neste egenskap. | Åpen, a47, 2026-12-04: bruker ønsker automatisk første rad og forstår ikke de deaktiverte sideknappene ved ett/fem treff. Se a48/a54. a48: første synlige rad velges, tidligere egenskap beholdes hvis synlig på siden; sideknapper skjules ved én side, eksplisitt forekomstnavigasjon på tvers av sider. Bevaring av egenskap på en annen side gjenstår. |
| GUI-025 | H | Samordne Analyse-navigasjonen før flere funksjoner innføres. Foreslått gruppering: Arkivstruktur, Noark 5-nivåer (metadata, verdifordelinger, individuelle analyser), Dokumenter og filformater (inkl. PUID og dokumentavstemming), Perioder og år, Bevaring og skjerming, Faglige vurderinger. U1/U2, avstemming og teknisk evidens tilgjengelig innen relevante områder. Frigjør hovedinnholdets plass ved å gruppere handlinger; ikke legg stadig nye fullbreddeknapper nederst. Bevar alle funksjoner, jobb-/omfangskontekst og de fire permanente hovedinngangene. Eksakt meny-/fane-/panelstruktur avklares før større ombygging. | Åpen, a47, 2026-12-04: fem fullbreddeknapper nederst i Analyse og flere frittstående handlinger over tabellen reduserer arbeidsområdet. Prioriter første samordning sammen med a48 fremfor å utsette alt til a54. a48: første kompakte handlingsrad med grupperte innganger over innhold, gjenbruk av eksisterende handlinger. Praktisk verifikasjon og full samordning gjenstår. |
| GUI-026 | H | Metadata og verdier: egen smal metadatareferansekolonne først, med søk/sortering på referanse og felt. Noark 5: versjonsspesifikk M-ID og eksakt kontekst/sti; ikke konstruer ID der koblingen mangler eller er flertydig. Gjør referansemodellen utvidbar til Noark 4, SIARD og andre metadatakataloger (se konsolidert backlog). Vis fortsatt ukjente og virksomhetsspesifikke felt. | Åpen, a47, 2026-12-04: bruker savner M-ID ved praktisk gjennomgang. a49: M-ID som første kolonne, søk på M-ID, eksakt XSD-kontekst og valgt versjon, lesbare katalog-/kravdetaljer og separate standard-/avleveringslister implementert. Praktisk test gjenstår. Ukjente felt beholdes uten konstruert ID; andre formater er ikke implementert. |

| GUI-027 | H | Faglige vurderinger på observerte verdier og eierobjekter: felles kildebundet historikk, direkte og relaterte indikatorer, og ingen automatisk statusarv. Bruk samme eksisterende register. | Åpen, a50: gruppe/manglende felt og enkeltobjekt i Metadata og verdier, med siste direkte faglige registrering og separate bobler. Eksisterende A4/A31/A37/PUID-funksjoner beholdes. a51: verifisert A50-projeksjon i samlet faglig status og A32-rapportvalg; historikk, antall, direkte og relaterte omfang holdes adskilt. Full tverrvisningsparitet, delmengder, filter med/uten registrering og praktisk retest gjenstår. |
| GUI-028 | H | Portabelt, skrivebeskyttet innsyn: én eksplisitt inngang uten jobbliste og fra Arkivstruktur; globalt/feltspesifikt/eksakt søk, sidevisning, nivå-/arkivdel-/underhierarkifilter og tilbake til valgt treff. Verifisert lokal dokumentkopi, tydelig frakoblet eller manglende Source, ingen lagring/validering i bevart Work. | Åpen, a52: første A37-baserte lesepilot med eksakt rapport- og indeksbinding, eksplisitt XML-tilkobling, lokal PDF/bilde/tekst-kopi og direkte objektmerknader. Brukerens praktiske søk, flytting, full Qt, øvrige dokumenttyper, full samlingshistorikk, relasjonsmetadata og INNSYN-T01–T17 gjenstår. Se [Portabelt innsyn](../architecture/PORTABELT-INNSYN-OG-BEVARING.md). a52-fix1: Innsyn foreslår aktiv jobb, tilbyr valg fra gjeldende jobbliste og eksisterende Work uten jobbliste, samt separat bevart kopi. Metadataetterarbeid for valgte uttrekk i eksisterende dialog og Kjør/Innsyn; A37 gjenbruk, egen rot-XML-indeks, målt tid/plass, søk i gjentatte/nøstede skalarfelt og attributter. Praktisk a52-fix1: metadataindeksering fullført for flere jobber, med målt tid/plass og gjenbruk av A37 der grunnlaget var gyldig. Ordinært Innsyn åpnet eksisterende objektindeks. Enter åpnet feilaktig Source-dialog; fix2 beholdes i a53. a53: separat, valgfri dokumentfulltekst med løpende status, avbrudd, fortsettelse og søk i lagret delvis indeks i ordinær Work. Reell dokumentkapasitet, ordinær kjøreprofil og øvrige INNSYN-punkter gjenstår. Praktisk a52: ordinært Innsyn foreslår aktiv jobb, viser objekter og verifisert XML ved tilkobling. Dette er ikke praktisk bekreftet flyttet/offline kopi eller full dokument-/historikknavigasjon. Se GUI-030 for samlet søk. |
| GUI-029 | H | Dokumentfulltekst: separat per-jobb-valg, status per fil/omfang, avbryt og fortsett, dekningsliste, treff-til-dokument/arkivstruktur. Ikke endre kontrollstatus. Etterarbeid: drabar splitter mellom jobbliste/resultat, husk størrelse, resultatstatus i kolonner. Innsyn: tekniske stier og SHA under Kilde og integritet. | Delvis a53: start/fortsett/avbrudd, søk og dekning, splitter i metadataetterarbeid. Praktisk a53: løpende fremdrift, stopp, treff i delvis indeks, fortsettelse og fullføring verifisert. Dekning og utelatelser vises separat; fullført er ikke lik full tekstdekning. Samlet flerjobbstatus, bedre lesbarhet, splitterlagring, omstartsgjenopptakelse, sluttindekssøk, direkte dokumentåpning og full NAV-paritet gjenstår a54. A270/A280 er forslag til valgfrie deljobber; ingen endring i eksisterende hovedjobb. Se [Dokumentfulltekst](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md). |

| GUI-030 | H | Én felles Innsyn-søkeflate: avkryssing av arkivstruktur/metadata, løpende journal, offentlig journal, endringslogg og dokumentinnhold; velg flere kilder. Synlig indeksstatus, dekning, omfang, treffantall per enhet, eksakt ordfrase kontra eksakt metadatafelt, ingen dobbeltelling. Arkivdel-/nivåfilter gjelder bare sikkert koblede treff, ellers vis manglende avgrensningsgrunnlag. Treff med dokumenttittel, saksnummer, journalpost, arkivdel og utdrag når dokumentert; tydelig kilde og teknisk filreferanse i detaljer. Direkte dokumentåpning og tilbake til søk; egen indeksklargjøring, ikke ny validering. | Åpen, a53, 2026-12-05: bruker måtte spørre hvor søk i dokumentinnhold ligger; separate vinduer for objekter, XML og dokumentfulltekst. Delvis dokumentindeks ga treff; en annen jobb uten dokumentindeks hadde deaktivert søk. Felles søk prioriteres i a54. |
| GUI-031 | H | Før start og fortsettelse av metadata-/dokumentindeksering: per-jobb oversikt over XML-filer/størrelser, dokumentinventar med undermapper, antall/typefordeling, eksisterende indeks og restarbeid. Anslag på tid, sluttindeks og ekstra diskplass (Work, midlertidig lokal cache/journal), faktisk ledig plass og usikkerhet; målbare historiske referanser. Vis løpende estimert gjenstående tid, behold aktiv tid og målinger etter avbrudd. | Åpen, a53: bruker ønsker oversikt før valg; start/fortsett viser samme generelle bekreftelse. Fullført dokumentindeksering gir lokal erfaringsreferanse; ikke universelt estimat. Reelle uttrekksmålinger beholdes utenfor repoet. Se faglig dokument og backlog. |
| GUI-032 | H | Valgfri planlegging og status for metadataindeks (foreslått A270) og dokumentfulltekst (foreslått A280) per jobb/kjøreprofil og etterarbeid. Separate valg, gjenbruk, synlig ventende/pågår/stoppet/ferdig og faktisk søkedekning i jobbliste/Kjøredetaljer; avbryt og fortsett uten å ødelegge ferdige kontroller. Ordinær logg/PREMIS og runner-kontrakt. | Åpen, a53: egne etterarbeidshandlinger finnes; A270/A280 er ikke registrerte deljobber. Integrasjon og avhengighets-/flerjobbregresjon gjenstår a54. |
| GUI-033 | M | Innsyn og fulltekstsøk: forklar hvorfor felt/knapper er deaktivert og tilby riktig klargjøring. Vis tilgjengelig, delvis, mangler, opptatt, sperret eller ingen søkbar tekst; status er per jobb. Ved indeksoppdatering bevar søkeord og synliggjør at nytt søk kreves, ikke tom liste uten forklaring. Norske Ja/Nei, konkret restarbeid ved Fortsett, statuskolonner og lesbare tekniske detaljer. | Åpen, a53: en jobb uten dokumentindeks har deaktivert søkefelt; a53 deaktiverer også søk under aktiv tekstjobb eller ved uavklart journal. en fullført indeksjobb viser søkeord, men tom liste etter at tidligere treff ble ugyldiggjort ved start/fortsettelse. Nytt søk er ikke dokumentert forsøkt; ikke konkluder med søkefeil. |

| GUI-034 | M | Setup: validerte ressursgrenser for dokumentindeksering (filstørrelse, PDF-sider, ekstraherte tegn, DOCX/XML-størrelse, tid, minne, inventar og diskreserve). Vis gjeldende policy i forhåndskontroll; endring må ikke blande ulike indeksrevisjoner. Behold eksplisitt valg for retry av terminale utelatelser og senere OCR. | Åpen, a53: grensene er hardkodede utviklingsvalg; ingen Setup-støtte. Prioriter etter trygg A270/A280-integrasjon og felles søk i a54. |

| GUI-035 | H | Setup – Indeksering: valg for tidlig automatisk ressursundersøkelse før én/flere ordinære jobber. Standard: automatisk dersom gyldig, komplett manuell undersøkelse for aktuelt omfang mangler. Alternativer: ikke automatisk; alltid automatisk. Vis valgt policy og grunnlag/tidspunkt i startdialogen. Manuelt grunnlag gjelder bare uendret jobbliste, jobber, plan, Source/Work, ressursinnstillinger og kjørehistorikk. Ny/avbrutt kjøring eller relevant endring ugyldiggjør grunnlaget. Obligatorisk sikkerhets-/lagringskontroll og rapportbundet kontroll ved A270/A280 beholdes uansett valg. | Implementert a59, praktisk akseptanse åpen: tre Setup-valg, øktbasert manuelt grunnlag, eksakt scope/generasjon, kontroll av kjente fil-/mappesignaturer og Work-historikk, ny diskplass. Gjenbruk kan fortsatt ha I/O-kostnad; test stor liste og omstart. |
| GUI-036 | H | Felles startdialog i Enkel og Avansert, for én eller flere jobber: vis eksakt utvalg, deljobber, A270/A280-valg per jobb, hva ressursundersøkelsen gjør, om den startes/gjenbrukes/utelates, siste tidspunkt, anslag for tid/ekstra Work/temp og plass per volum, usikkerhet og sperrer. Tilby «Undersøk ressursbehov», «Kjør med indeksering», «Kjør uten indeksering» og «Avbryt». Indeksvalg må være eksplisitte; med betyr kun valgte indekser, uten betyr ingen A270/A280 i den godkjente nye kjøreplanen. Vis konsekvens for lagret plan før bekreftelse; behold gjenbrukbar profil, øvrige jobber, historikk og eksisterende kontrollpunkt. Ingen ny kjøring fra dialogåpning alene. | Implementert a59, praktisk akseptanse åpen: felles startdialog, lagrede per-jobb-valg, eksplisitt med/kun valgt A270/uten, bekreft lagret planendring før ordinær preflight, ingen endring av påbegynt jobb. |
| GUI-037 | H | Responsiv ressursundersøkelse før start av én/flere jobber: åpne felles startdialog før I/O, undersøk metadata for hele valgt omfang først, deretter dokumentmapper. Vis fase, jobb, medgått tid, filer og byte fortløpende; vis ubestemt fremdrift når totalen ikke er kjent. Brukeren kan fortsette undersøkelsen, avbryte dokumentfasen og kjøre med eksplisitt valgt A270, avbryte hele den valgfrie undersøkelsen og kjøre uten A270/A280, eller avbryte hele oppstarten. Behold komplette, fortsatt gyldige metadataanslag; ikke presenter delvis dokumentinventar som ferdig. Ved avbrudd: stopp arbeideren sikkert, ikke vent på full skanning, behold ordinær preflight og krev uttrykkelig startvalg; utelatte indekser kan kjøres separat senere. | Implementert a59, praktisk akseptanse åpen: metadata for alle først, dokumentfase i QThread, fil-/byte-/tidsvisning, fasevise komplette anslag og sikkert avbrudd før vanlig start. Blokkert I/O kan forsinke avbrudd. |

| GUI-038 | M | Avansert – Oversikt over aktiv jobb: kompakter hovedkontroller, A270/A280, kjøreprofil og ressursbehov. Vis kontrollvalg og ressursstatus side om side når panelet har tilstrekkelig faktisk bredde; legg dem under hverandre ved smal visning. Grupper korte handlingsknapper fremfor separate fullbredderader. Lagringsroller kan vises kompakt, men hele Source/Work/AIP-stier, status, varsler og anslag må fortsatt være lesbare via eksisterende detaljer. Behold alle fire hovedinnganger, start/fortsett, indeksundersøkelse og etterarbeid, også ved liten tilgjengelig høyde. Planlagt indeks, sist undersøkt ressursanslag og faktisk indeksstatus er fortsatt ulike fakta. | Åpen, a61, 2026-12-06: den nye oversikten er synlig og brukbar, men høyden med lagringsroller, kontrollvalg og ressursanslag krever rulling eller større øvre panel. Gjenbruk a60s kompakte layoutprinsipper og a61s kontroller. Se GUI-002/012/031/032. |
| GUI-039 | M | Avansert – Jobber: plasser Merk viste, Fjern merking, antall merkede (inkludert skjulte), Kolonner og Kjøreplan for merkede på én kompakt handlingsrad når bredden tillater det; bruk to rader på smalere paneler. Behold synlig antall og forklaring av omfang. Merk viste gjelder bare viste rader; tidligere merkede skjulte jobber skal fortsatt telles etter a61-kontrakten. Aktiv jobb og merket utvalg holdes adskilt. Ikke endre planleggerens omfang, valgkontrakt eller Start/Fortsett. | Åpen, a61, 2026-12-06: merkingsknappene og kjøreplan for merkede bruker to rader også når bedre horisontal plassutnyttelse kan være mulig. Test langt navn, flere merkede jobber, filter, kolonnemeny og smalt/bredt jobbpanel. |
| GUI-040 | M | Avansert – én skjerm: forbedre og retest plassdeling mellom Jobber, Arbeidsflyt, Oversikt, Aktivitet og Systemlogg. Bruk eksisterende dragbare dock-/splittere og arbeidsflatevalg. Brukeren må kunne prioritere øvre oversikt eller nedre Kjøreløp/Kjørelogg, enkelt gjenopprette en balansert visning og åpne/feste eksisterende aktivitetsvisninger i eget vindu. Vurder kompakt/fokusert visning av sekundære paneler der eksisterende mekanisme ikke er tilstrekkelig. Bevar aktiv jobb, valgt historikk, merking, filter og live fremdrift ved omdisponering. Husk eksplisitte panelstørrelser og arbeidsflate lokalt; automatisk tilpasning må ikke overstyre manuell plassdeling. Scroll-reserve og tilgang til nødvendige stopp-/status-/loggfunksjoner beholdes. | Åpen, a61, 2026-12-06: større øvre høyre felt gir mindre synlig Aktivitet/Systemlogg på én skjerm. Dette er en naturlig plassavveining, ikke dokumentert feil i splitter eller lagring. Retest GUI-003/004/012/017/022 på én skjerm før ny geometriendring. |
| GUI-041 | L | Startbekreftelser for én/flere jobber: norske Ja/Nei- og Avbryt-knapper i stedet for Yes/No, også på system med annet grensesnittspråk. Behold eksakt jobbomfang, rekkefølge, standardvalg, tastaturstøtte og eksisterende bekreftelses-/avbruddssemantikk. Avbryt eller lukk skal aldri starte kjøring. Gjelder begge modi; se GUI-009/033/036. | Åpen, a62, 2026-12-06: første bekreftelse før flerjobbstart viste Yes/No. |
| GUI-042 | M | Kjøreplan og ressursbehov: vis A-ID og lesbart norsk deljobbnavn fra eksisterende operasjonsregister, i faktisk planlagt rekkefølge. Bruk samme navn i startdialog, planlegger og Arbeidsflyt; intern operasjons-ID tilgjengelig som teknisk detalj/verktøytips. Behold lagrede ID-er, avhengigheter og forskjellen mellom plan og gjennomført kjøring. Se GUI-018/020/036. | Åpen, a62, 2026-12-06: detaljpanelet i startdialogen viste interne operasjonsnavn. |
| GUI-043 | M | Kjøreplan og ressursbehov: lesbare, manuelt justerbare kolonner for uttrekk, XML, dokumentantall/-størrelse og A270/A280 tid/plass; fullstendige intervaller i detaljer og verktøytips ved avkorting. Vurder automatisk førstegangsbredde, separate tid-/plasskolonner og lokal lagring av bredder; ikke overstyr manuelle valg. Behold synlig utvalg, ukjente/avbrutte anslag, sperrer, samlet plass per volum og start-/avbruddsknapper også på mindre skjermer. Samme kontrakt i manuell planlegger og felles startdialog. Se GUI-012/018/031/036. | Åpen, a62, 2026-12-06: tid-/plassintervaller og uttrekksnavn ble avkortet i tabell, men radens detaljer viste mer informasjon. |
| GUI-044 | M | Setup – Ytelsesprofil: Automatisk (standard), Treg disk / ekstern USB / nettverk, Lokal SSD / NVMe, Høy ytelse med RAM og Egendefinert. Vis effektivt valgt oppsett, kjente Source-/Work-/tempvolumer, målegrunnlag, CPU og tilgjengelig RAM. Valg av godkjent lokal temp/cache, minnebudsjett, arbeidere, diskreserve og målingspolicy; avanserte valg kan foldes ut. Lokal ytelsesprofil er ikke en kjøreprofil. Manglende eller ugyldige målinger gir synlig, sikker reservepolicy. Se YT-01–08. | Åpen, etter a62; ikke implementert. |
| GUI-045 | H | Kjøreplan og ressursbehov i begge modi: vis adaptivt tids-/plassanslag, valgt ytelsesprofil og målegrunnlag per jobb/volum. Skill medietype, transport, faktisk måling, antakelser og historiske erfaringstall. Vis usikkerhet, tidspunkt, ressursgrenser og ukjente verdier. Frivillig og avbrytbar ytelsesmåling, med mulighet for å kjøre uten. Oppdater gjenstående tid fra målt hastighet; sammenlign godkjent anslag med faktisk aktiv tid, veggklokketid og Work-/temp-plass etter kjøring. Se GUI-031/035–037 og YT-01–08. | Åpen, etter a62: generelle intervaller og delvis kontrollpunktbaserte anslag finnes; maskin- og volumtilpasning gjenstår. |
| GUI-046 | H | Enkel modus: «Bytt uttrekk», «Legg til nytt uttrekk» og lagringsknapper skal frigjøres etter ferdig, feilet eller avbrutt kjøring når arbeidstråden faktisk er ferdig. Behold låsen mens API, arbeidstråd eller jobbkontroller er opptatt. | Rettet i a63 på kodenivå; praktisk retest åpen. |
| GUI-047 | H | Kjøredetaljer: skill teknisk deljobbresultat i historikken fra gjeldende, autoritativt lagret kontrollpunkt. Lagringsfeil etter teknisk OK skal ikke tolkes som lagret fullføring eller feil i selve analysen. | a63: separat kontekst i detaljvisning; praktisk retest åpen. |
| GUI-048 | H | Felles status for aktiv deljobb i Enkel, Avansert, integrerte og fristilte kjøreflater: separat alder på livstegn og målbar fremdrift, medgått deljobbtid, eksakt antall behandlede og total (eller ukjent total), søkbar tekst der relevant, målt hastighet og forsiktig resttidsanslag. Gjentatte identiske meldinger og GUI-ticks skal ikke nullstille målbar fremdrift. Skill klargjøring, filbehandling, sluttkontroll og lagret fullføring. Periodiske innholdsfrie milepæler ved store datasett; begrens meldingsmengden. | a64: felles telemetri, A280-tellere/periodisk logg, A270-tellere med ukjent total og kjente Siegfried-tellere; praktisk Windows, andre produsenter, ytelseskalibrering og avbrutt/gjenopptatt kjøring gjenstår. |
| GUI-049 | H | Under pågående enkelt-/flerjobbkjøring: skill faktisk kjørende jobb fra valgt jobb for skrivebeskyttet visning. Tillat bytte til andre jobber, innsyn i ferdige jobbers resultater/indekser og historikk uten å endre kjøreplan, status, Source eller Work. Behold sperrer mot endring, nullstilling, ny kjøring og utrygge samtidige lesere. Gjelder begge modi og fristilte vinduer. | Åpen; observert ved a63. Ikke løst ved frigjøring etter avslutning i GUI-046. |
| GUI-050 | M | Kjøredetaljer: fristilt vindustittel, aktiv jobb, deljobbliste, historikk og logg skal ha samsvarende jobbkontekst ved overgang til neste jobb. Fast historisk visning skal være eksplisitt merket, ikke få ny jobbdata under gammel tittel. | Åpen; observert ved flerjobbkjøring i a63. |
| GUI-051 | H | Før fortsettelse: ressursundersøkelse/totalanslag skal omfatte gjenværende A270/A280 også for påbegynt jobb, uten å endre dens plan eller kontrollpunkt. Hvis bare nye jobber undersøkes, vis eksplisitt delomfang og ukjent totalsum. | Implementert i a19. Praktisk flerjobbtest på Windows gjenstår. |

## Avsluttede punkter

Ingen hele ToDo-punkter lukkes nå. Praktisk a45-test 2026-12-04 på eksisterende lokale arbeidsjobber er avsluttet ifølge bruker. Delresultater er registrert på GUI-001/002/015; øvrige jobbtilstander og full NAV-paritet er ikke dokumentert verifisert. Ingen ny kontrollkjøring er nødvendig for disse GUI-punktene. Praktisk a47-test avsluttet 2026-12-04 ifølge bruker; delresultater og åpne forbedringer registrert i GUI-017/022/024–026. Metadata og verdier åpnes etter fix1; eksakt krasjårsak og full GUI-paritet er ikke dokumentert verifisert.
Praktiske a52/a53-delresultater og åpne forbedringspunkter er registrert i GUI-002/010/022/028–033. Ingen hele punkter lukkes på grunnlag av delvis praktisk test.

## Nye funn

Legg til neste ledige `GUI-048` osv. i tabellen. Bruk for eksempel:

`GUI-nnn | prioritet | arbeidsflate: faktisk -> ønsket | Åpen, dato, versjon`

## Oppfølging etter a54-implementasjon

- GUI-028/030/033: Felles søkefane med kildevalg, dekningsstatus, separat
  treffantall/enhet, kontekst, dokumentåpning og beholdt Arkivstruktur-fane.
  Tekniske bindinger ligger under Kilde og integritet. Ugyldiggjort treffliste
  ber om nytt søk. Full arkivdel-/nivåfiltrering i fellessøket og komplett
  metadata-til-objektkobling gjenstår. Native Qt og praktisk akseptanse åpne.
- GUI-029/031/032: Felles indeksstatus-/klargjøringsdialog med valg per jobb,
  forhåndskontroll, estimat og separat dokumentkontrollpunkt. A270/A280 er
  registrert og valgbare i egendefinerte profiler. Normal runner-/PREMIS-
  kjøring og varig status i hovedjobbliste og Kjøredetaljer gjenstår å teste
  og konsolidere. Ikke marker ferdig uten faktisk akseptanse.
- GUI-034: Validerte ressursgrenser i Setup er implementert. Default gir
  kompatibel a53-revisjon, endrede grenser gir egen dokumentindeks.
  Full Setup-regresjon og omstart gjenstår.
- Nye søke- og indeksdialoger har drabare splittere med lagring. Øvrig
  vindusgeometri, felles splittervalg, gamle knapper og NAV-paritet står
  fortsatt åpent. Ingen hele ToDo-punkter lukkes i a54.


### a55 – indeksstatus (oppfølging av eksisterende punkter)

Separate A270/A280-kolonner og felles statusinngang i Enkel-oversikten er
implementert. Statusdialogen skiller valg for kjøring fra status/dekning og
kan undersøke alle jobber uten avkryssing. Tidsstemplet status må ikke tolkes
som live-kontroll. Akseptanse: små/store skjermer, modusbytte, frakoblet Work,
valgt jobb, oppdatert rapportgrunnlag, avbrudd/fortsettelse og historievisning.
Behold eksisterende NAV-/GUI-ID-er; ingen punkter lukkes kun på grunnlag av kode.

## a56 – gjennomgang per GUI-ToDo-ID

Baseline: `dev-0.2.7-alpha`, `dda672ddd225a48b87ec02c5b3c73f279bec7508`
(a55). Den pushede testoppsummeringen viser 5617 kjørt, 5567 bestått,
50 hoppet over, ingen feil. Dette er ikke akseptanse per krav.
Gjennomgangen følger `gui_qt/__main__.py`, installasjonskjeden og
relevante kodeutdrag i den låste revisjonen; de gjennomgåtte lokale
erstatningsfilene er kontrollert med Git-blobhash. Hele repository og
native Qt var ikke tilgjengelig under a56-gjennomgangen.

Status: **D** = delvis kodebelegg for kravet (ikke full paritet),
**K** = relevant komponent kartlagt, ende-til-ende-rute eller vesentlig
kravdel fortsatt ikke bekreftet, **R** = konkret rettelse i dette
inkrementet, praktisk akseptanse fortsatt åpen. Ingen krav lukkes her.
NAV-referansene peker på [NAV-kartet](../gui/DETALJNAVIGASJON-OG-INNSYN.md).
Historiske rader og praktiske observasjoner over beholdes. R-merking
angir bare rettet del av et punkt. Gjennomfør praktisk retest uten å
omkjøre ferdige kontroller bare for GUI-verifisering.

<!-- audit-matrix-start -->
| GUI-ID | Status | Kodebelegg / konkret endring | Relatert NAV | Resterende akseptanse |
| --- | --- | --- | --- | --- |
| GUI-001 | D | navigation_v027_a45.extend_navigation_v45._a45_route_open | NAV-01 | Ferdig jobb har Oversikt-rute; retest ny/klar/feil/avbrutt og manuelt steg. |
| GUI-002 | D | navigation_v027_a45.install_navigation_v45/workspace_grid; a48.install_analysis | NAV-01, 02, 41 | Fire innganger finnes; behold Funnvurdering-funksjon, konsolider dubletter i a57. |
| GUI-003 | K | window_positions_v0114_a1.WindowPositionController; advanced_splitter_v027_a16 | NAV-02, 54 | Laptop/widescreen; brukerdratt bredde skal ikke overskrives. |
| GUI-004 | K | advanced_splitter_v027_a16.install_visible_run_history_splitter; navigation_v027_a45.wire_detached | NAV-05, 06 | Fest/løsne, splitter og plassfordeling må retestes. |
| GUI-005 | K | setup_tool_health_v024_a5.install_tool_health_setup; format_assessment_layout_v026_a2 | NAV-50, 51 | Setup-størrelse, rulling, DPI, nye policyfelt. |
| GUI-006 | K | navigation_v027_a45.planned_details; a48.install_run_navigation | NAV-03, 04, 08 | Verifiser tillegg-ID, read-only historikk og at stopp/avkryssing ikke åpner feil dialog. |
| GUI-007 | D | run_status_v027_a23.refresh_plan/refresh; a55 indeksstatus | NAV-07, 08 | Aktiv etterjobb vs historisk 100 %, flere jobber og restarbeid. |
| GUI-008 | R | a48.install_run_navigation bruker local_time; a56 bruker felles format_run_timestamp i indeksstatus, indeksdialog og jobbliste | NAV-05, 06, 08 | Rå UTC beholdt. Retest norsk lokal tid, sommer/vinter og ukjent eldre tid i alle visninger. |
| GUI-009 | R | depot_review_v019_a2.ReviewEvidenceDialog: Close har eksplisitt Lukk | NAV-38 | Én konkret knapp rettet; øvrige norske etiketter og entall/flertall retestes. |
| GUI-010 | D | metadata_distribution_v027_a47._load_fields; insight_search_v027_a54.SearchPanel.run_search | NAV-14, 18–21 | Enter/clear/søk i alle flater, C19 vs Avstemming og felles omfang. |
| GUI-011 | D | noark5_document_workbench_v027_a6._selected_formats/_apply_filter; a9._show_groups | NAV-22, 23, 26 | Sortering, MIN/MAX, merk/fjern, størrelse og stor tabell. |
| GUI-012 | K | window_positions_v0114_a1.restored_main_rect; depot_review_v019_a2._dialog_size | NAV-54 | Praktisk laptop, stor skjerm og kontrast; ingen full geometriendring i a56. |
| GUI-013 | D | detail_integration_v027_a48.install_analysis; a45.workspace_grid | NAV-01, 11, 28, 29 | Språk og kompakte navn uten tap av funksjoner i a57. |
| GUI-014 | D | professional_status_v027_a33; observed_assessments_v027_a50.ReviewDialog | NAV-26, 27, 45 | Boble-/statusparitet på nivå 1–9 og KS, direkte/relaterte, ingen arv. |
| GUI-015 | D | navigation_v027_a45; detail_integration_v027_a48.install_run_navigation | NAV-01–54 | Full paritet knapp/Enter/dobbeltklikk/kontekstmeny og tilbakeflyt åpen; NAV-matrisen under faglig hovedkart. |
| GUI-016 | D | detail_integration_v027_a48.install_classic/install_ks/install_objects | NAV-10, 21, 37, 44 | Store XML/JSON, intern lesing, sikker ekstern kopi og kildebinding. |
| GUI-017 | K | window_positions_v0114_a1.WindowPositionController._load_main_rect/_save_main/_save_result | NAV-01, 05, 54 | Prioriter separat modusgeometri, samme skjerm og fallback i a57; ekte Windows/DPI-test. |
| GUI-018 | D | individual_analysis_v027_a46.show_detail; a48._a11_open_operation_results | NAV-11, 13, 31–37 | Lesbart faglig først, ikke bare UUID/hash/JSON; retest alle gamle faner. |
| GUI-019 | R | depot_review_v019_a2.current_row/_apply_filter/set_snapshots og index_batch_v027_a54.detail_for_row | NAV-38, 39, 08 | Ny test av skjult rad, kontekstforelder, ukjent grunnlag og radvalg; Windows Qt gjenstår. |
| GUI-020 | D | detail_integration_v027_a48.install_run_navigation/_a11_open_operation_results | NAV-03–06 | Én kjøring direkte; flere med valg, A-ID og lokal tid, korrekt logg og resultat; tillegg/paritet åpent. |
| GUI-021 | D | ks_progress_v027_a50.install; report_workflow_v027_a51.install | NAV-41–48 | Praktisk KS-fase, gjenstående og mottakerforhåndsvisning; ingen tvungen lagring. |
| GUI-022 | D | panel_orientation_v027_a47.save; detail_integration_v027_a48.install_setup; a54 lagret splitter | NAV-11, 19, 50–51 | Behold brukerens orientering og splitter per flate, retest restart og begge modi. |
| GUI-023 | D | individual_analysis_v027_a46.IndividualAnalysisDialog.show_detail; metadata_distribution_v027_a47 | NAV-11, 14, 18 | Lesbar status, måleenhet, ID-søk og verdigrupper i alle omfang. |
| GUI-024 | D | metadata_distribution_v027_a47._load_fields/_load_groups; a56 retter separat Depotvurdering | NAV-14, 15, 38 | Bevar valgt felt og side, null treff tømmer verdi, deaktiverer handling; retest native. |
| GUI-025 | D | detail_integration_v027_a48.install_analysis | NAV-11–18, 28–29 | Grupperte knapper finnes; full konsolidering, behold alle funksjoner i a57. |
| GUI-026 | D | metadata_reference_v027_a49.CatalogueDialog; a47._load_fields | NAV-14, 36 | Eksakt M-ID, versjon, søk og sortering; ikke konstruer referanse. |
| GUI-027 | D | observed_assessments_v027_a50.open_group/open_owner; report_workflow_v027_a51.install | NAV-15, 26, 27, 45 | Verifiser direkte/relatert historikk og samme register i alle flater. |
| GUI-028 | D | portable_insight_v027_a52.AccessDialog/open_preserved/open_browser | NAV-19–24 | Flyttet kopi, offline, verifisert dokument, ingen Source/Work-mutasjon, tilbakeflyt. |
| GUI-029 | D | index_batch_v027_a54.start_jobs/pause; document_index_v027_a53; a55 kjede | NAV-07, 08, 23 | Start/avbrudd/omstart/fortsettelse, utelatelser, separat kontrollstatus og splitter. |
| GUI-030 | D | insight_search_v027_a54.SearchPanel | NAV-19–24 | Felles kildevalg og dekning finnes; felles arkivdel-/nivåavgrensning og full kobling fortsatt åpen. |
| GUI-031 | D | index_preflight_v027_a54; index_batch_v027_a54.inspect/approve_one | NAV-08, 50 | Inventar, ressursbehov, diskreserve og anslag på representativt materiale. |
| GUI-032 | D | index_projection_v027_a55; index_batch_v027_a54; a55 executor | NAV-03, 07, 08, 51 | A270/A280 opt-in, status og logg; praktisk ordinær profil/etterarbeid og restart. |
| GUI-033 | D | insight_search_v027_a54.SearchPanel.invalidate/load/select | NAV-19–24 | Manglende/delvis/opptatt, dekningsforklaring, behold søkeord og nytt søk ved invalidert grunnlag. |
| GUI-034 | D | index_policy_v027_a54; detail_integration_v027_a48.install_setup; a55 preflight | NAV-50, 51 | Policyvalg, validering, separat revisjon og omstart; full Windows/Setup akseptanse. |
<!-- audit-matrix-end -->

## a57 – konsolidering av eksisterende arbeidsflater

Baseline: a56, `35b600fe4c6ba3c3c2dca35fda26591a1e2156ac`.
Følgende er konkrete endringer, ikke lukking av hele krav. Ingen ny faglig
analyse, omkjøring av historiske kontroller eller endring av Source/Work.

| GUI-ID | Implementert i a57 | Praktisk akseptanse som gjenstår |
| --- | --- | --- |
| GUI-002 | Fjern duplikat av Analyse i Enkel-oversikt bare når Analyse-inngangen finnes og A44-handlingen er resultatvisning. Start/Fortsett og separat Funnvurdering beholdes. | Begge modi, alle jobbtilstander, tilgjengelig inngang ved endret/ugyldig valg. |
| GUI-013 / GUI-025 | Kompakt rutenett i Analyse, kortere navn, forklarende verktøytips; eksisterende knapper, menyhandlinger og omfangsvalg gjenbrukes. | Faktisk plass på laptop og stor skjerm, øvrige Resultatvisninger og KS; videre faglig gruppering ved behov. |
| GUI-015 | Synlig Detaljer for jobb, deljobbplan og kjøringshistorikk; historikkens kontekstmeny, Enter/dobbeltklikk i resultatdialog og Depotvurdering. Skjult eller ikke valgt rad er ikke handlingsmål. | Full NAV-paritet, øvrige kontekstmenyer og frakoblede visninger, tilbakeflyt i native Qt. |
| GUI-017 | Separat lokal normalgeometri, skjermrelativ plassering og maksimering per modus. Gjenbruk a14-kontroller og eksisterende lagringstimer. | Windows ved blandet DPI, omstart, avbrutt modusbytte, auto-tilpasning, frakoblet skjerm og plassering/lagring av underordnede dialoger. |
| GUI-018 | Kjøringsdetaljer og resultatdialog viser teknisk status, lokal tid, registrerte resultatfiler og advarsler før teknisk identitet. Ingen slutning om faglig godkjenning. | Øvrige Analyse-/Resultatvisninger, faglige sammendrag og alle tidligere faner. |
| GUI-022 | Depotvurdering bruker eksisterende felles panelorientering, egen lokal preferansenøkkel og splitterforhold. Førstegangsjusteringen overstyrer ikke valgt forhold. | Begge orienteringer, rad/filterbevaring, omstart og øvrige delrammer. |

Modusgeometri bruker eksisterende lokale innstillinger; den tar ikke over
andre vinduers geometri eller eksplisitt auto-tilpasning. Når vinduets faktiske
minstestørrelse ikke får plass på valgt skjerm, gjøres ikke en ny umulig
størrelsesforespørsel. Native geometri/DPI og eventuelt videre behov for
reserveplassering må testes. Eksisterende NAV-/GUI-matriser beholdes.



## a58 – kjøreplan og tidlig indeksressurskontroll

GUI-029/031/032 utvides med eksplisitte A270/A280-valg i steg 3 i Enkel,
plan- og anslagskolonner i Avansert og en felles avkryssbar jobbliste for
profil- og deljobbvalg. Planlagt deljobb er ikke synonymt med klargjort indeks.
Felles planlegger støtter Merk alle/Fjern alle, individuell og samlet endring
og lagring av en valgt plan som egendefinert profil. Obligatorisk avledet
rapportkjede kan ikke fjernes som løs deljobb. Historiske jobber forblir på
separat etterarbeidsvei. Tidlig ressurskontroll vises før ordinær start for
én/flere jobber; den skal kunne avbrytes uten start. Estimater i begge modi
viser siste undersøkelse; faktisk rapportbundet preflight beholdes.
Praktisk akseptanse: lagre/åpne igjen, bytt modus, velg bare noen jobber,
kontroller at valgt profil og A270/A280 beholdes ved Start/Fortsett og
Kjør alle klare; kontroller ledig plass på felles/separate volum, null indeksvalg,
endret Work og avbrutt inventering. Ingen tidligere GUI-ID lukkes automatisk.


### Åpne akseptansepunkter etter a58 (GUI-035/036/037)

- Setup-valget skal beholdes ved omstart; standard for nye installasjoner
  er betinget automatisk undersøkelse. Ved manglende eller usikkert manuelt
  grunnlag skal standarden undersøke på nytt, ikke anta at alt er kontrollert.
- Vis planlagt A270/A280, gyldighet og siste undersøkelse i steg 3, Oversikt
  og Avansert. I startdialogen vis alle aktuelle jobber, ikke bare aktiv rad.
  Avkryssing i eksempler er ikke ny standard: initialt vises lagret plan.
- Test hver Setup-policy med og uten komplett manuell undersøkelse, delvis
  undersøkt utvalg, bytte/redigering av jobbliste, ny jobbkjøring, avbrudd,
  endret Source/Work og relevante innstillinger. Kjør uten indeksering skal
  ikke skjule en lagrings-/sikkerhetssperre for de ordinære kontrollene.
- GUI-031/032: mål faktisk tid og plass mot anslag; kontroller ved lagring,
  gjenåpning og modusbytte. Behold praktisk retest av 54 NAV-punkter og
  tidligere GUI-punkter. Ikke lukk krav på grunnlag av syntetiske tester.

- GUI-037: vis dialogen før første inventar-I/O og hold GUI responsivt
  under store dokumentinventarer. Test metadatafase først for alle valgte
  jobber, fremdrift uten kjent total, delvis avbrutt dokumentundersøkelse,
  start med kun A270, start uten begge indekser, full avbryt og utdatert
  grunnlag. Komplett metadataanslag skal ikke gå tapt ved dokumentavbrudd;
  uferdig A280-anslag skal ikke gjenbrukes som komplett. Test at kansellering
  avslutter arbeid sikkert, at det ikke oppstår dobbel start eller sent
  resultat for feil jobb, og at ordinære sperrer fortsatt virker. Native
  akseptanse på store uttrekk, også når I/O er tregt; ikke krev at alle
  dokumentmapper er ferdig undersøkt før ordinær start uten A280.

GUI-035, GUI-036 og GUI-037 er implementert i a59, men praktisk akseptanse er fortsatt åpen; a56-matrisen for GUI-001–034 er en
historisk gjennomgang og endres ikke. Neste samlede akseptanse omfatter
GUI-001–037 og NAV-01–54.


## a60 – kompaktering av Enkel modus (GUI-002/012/017/025)

Praktisk a59 viste at steg 3 ble høyt etter at indeksvalg og ressursstatus
ble lagt over de fire hovedkontrollene. a60 omgrupperer eksisterende
Qt-kontroller, uten endring av kjøring eller lagrede planer. Mindre topp-/
nav-luft, bredere tilgjengelig innhold, to samlede kontrollpaneler, kortere
jobbvelger og ingen ekstra fullbreddeknapp for hver nye handling. Åpne og
Lagre som ligger under Flere valg > Jobbliste; Nullstill og selektiv
deljobbkjøring ligger under Flere valg. Menyhandlingene speiler originalenes
tilgjengelighet og utløser samme callback. Eksisterende lagringsstatus,
kjørebeskyttelse, etterkontroll, fremdrift og advarselstekster beholdes.
De fire resultatinngangene i Kjøring og Oversikt går fra én rad til to eller
én kolonne etter faktisk plassbehov. Paneler går under hverandre ved trang
bredde. Ingen ny timer eller direkte vindusresize; eksisterende auto-fit,
manuell geometri og scroll-reserve beholdes.

Praktisk akseptanse gjenstår: 1920 × 1080 ved 125 % og 1366 × 768 ved 100 %,
normal og maksimert, blandet DPI, lys/mørk og større skrifter. Kontroller
ledig plass uten unødvendig rulling for nye/klare jobber, synlige advarsler
og pågående/avbrutte/ferdige jobber, alle fire resultatruter, menypunktenes
tilgjengelighet, lagring, modusbytte, og automatisk/manuell størrelse. Ikke
fjern scroll-reserven for små vinduer eller lange meldinger. Ingen hel
GUI-ID lukkes før praktisk verifisering; fortsatt 37 GUI- og 54 NAV-punkter.


## a61 – planlegging og kolonner i Avansert modus (GUI-003/012/031/032)

Avansert viser kjøreplan og ressursgrunnlag i Oversikt over aktiv jobb, med
beholdte fire hovedinnganger, lagringsroller og eksisterende startknapper.
DWM-hovedkontroll med avhengig rapportkjede endres via profil; øvrige
hovedkontroller og A270/A280 kan velges direkte for aktiv, ikke-kjørt jobb.
Alle planendringer bruker eksisterende felles API, avhengighetskontroll og
vern av historiske jobber. Ressursanslag, faktisk indeksstatus og planvalg
vises separat. Manuell undersøkelse åpner samme a59-dialog før inventar-I/O.

Jobbmerking er lokal, uavhengig av aktiv rad og ordinære startutvalg. Merk
viste markerer alle viste Noark 5-rader; tidligere merkede skjulte rader
beholdes og telles eksplisitt. Felles planlegger forhåndsvelger nøyaktig
merkede jobber, mens aktive enkeltjobbknapper avgrenser til aktiv jobb.
Ny/åpnet jobbliste, Lagre som eller endret jobbidentitet avviser gamle merker.
Kolonnemeny husker synlighet og ekstra kolonnebredder lokalt. Identitets- og
merkekolonnene er faste; standardkolonner viser planvalg og grunnstatus, mens
sist kontrollert indeksstatus og anslagskolonner kan velges. Lagre som
gjenbruker eksisterende QAction. Ingen nye kjøreveier eller endret .n5jobs.

Praktisk akseptanse: merk to jobber med en tredje aktiv; filtrer, oppfrisk,
endre rekkefølge og bytt modus. Bekreft eksakt valgt omfang i planleggeren,
lagring, gjenåpning, kolonnepreferanser og standardreset; historiske jobber
kan ikke omplanlegges via nye valg. Kontroller aktiv ressursvisning før/etter
undersøkelse, avbrutt dokumentfase, endret Work og ny kjøring. Test små/store
skjermer og at ordinære Kjør valgt/Kjør alle klare/Fortsett fortsatt har
samme omfang. Ingen hel GUI-ID lukkes uten praktisk akseptanse; 37 GUI- og
54 NAV-krav beholdes.


## Praktisk a61-oppfølging – Avansert på én skjerm (2026-12-06)

Det nye kontroll-/indekspanelet og jobbmerkingen er synlige i praktisk a61.
Brukeren har prioritert øvre høyre oversikt; nedre aktivitet og systemlogg
får da mindre høyde. Det er ikke et krav at alle paneler skal vise hele
innholdet samtidig på én skjerm. Ingen feil i lagring av splitterforhold
eller separat vindusgeometri er konstatert av denne observasjonen alene.

GUI-038–040 følges som mindre ergonomiske forbedringer. Ikke bygg ny
kjøre- eller indekslogikk, endre jobblisteformatet eller bytt ut eksisterende
arbeidsflate-/dockmekanismer bare for å spare plass. Kjør videre praktisk
flerjobbregresjon i a61; vurder forbedringene samlet i et senere GUI-increment.

Akseptanse ved senere implementasjon:

- 1920 × 1080 ved 125 % og 1366 × 768 ved 100 % på én skjerm; test normal
  og maksimert visning, lys/mørk, større skrift og smal/bred dock. Bruk Qt
  logisk tilgjengelig bredde/høyde, ikke en fast antakelse om oppløsning.
- Aktiv oversikt: kontrollvalg/anslag ved siden av hverandre når de passer,
  sikker ombryting/rulling ellers. Alle fire hovedinnganger, indeksetterarbeid,
  ressursundersøkelse, advarsler, stopphandling og lagringsdetaljer nås uten
  tekstklipping. Ikke reduser skriftstørrelse for å oppnå dette.
- Jobber: kompakt merkingsrad uten at skjulte merker, aktiv jobb, filter,
  kolonnepreferanser eller planleggerens eksakte omfang endres.
- Aktivitet og Systemlogg: dra splittere, prioriter oversikt eller kjøreløp,
  åpne/fest eget vindu og gjenopprett arbeidsflate. Kontroller omstart og
  modusbytte samt synlighet under aktiv kjøring og avbrudd. Ingen ny
  kjøring kreves bare for å undersøke inaktivt layoutoppsett.
- Registrer faktisk native Windows/Qt-verifisering, også ved utilgjengelig
  plass. Ikke lukk GUI-003/004/012/017/022 eller GUI-038–040 ved kode alene.

Gjeldende akseptanseomfang: GUI-001–040 og NAV-01–54 (40 GUI- og 54 NAV-krav).
Historiske gjennomgangsmatriser og tidligere milepælsantall beholdes.


## Etter a62 – startdialog og lesbar ressursplan

Praktisk observasjon 2026-12-06: automatisk ressursundersøkelse ved
flerjobbstart i Enkel modus fullførte både metadata- og dokumentfasen uten
sperrer etter a62. A270/A280 var valgt i alle aktuelle planer. Dette er
verifisering av tidlig inventar på det aktuelle volumet, ikke av faktisk
indeksbygging, alle Setup-valg eller full flerjobbkjøring.

Åpne GUI-041–043 supplerer GUI-009/012/018/020/031/033/036: norske
bekreftelsesknapper, registrerte norske deljobbnavn med A-ID, og lesbare
ressurskolonner med tilgang til fulle verdier. Retest både manuell
planlegger og startdialog i begge modi, ved smale og brede vinduer, med
flere jobber, lange intervaller og ukjente eller sperrede anslag. Endre
ikke bekreftelsessemantikk, kjøreomfang, profil, rekkefølge eller sikkerhet.

Under GUI-031 beholdes også åpen praktisk kontroll av anslag mot målt
ressursbruk per A270/A280. Se indeksarkitekturen. Ikke registrer faktiske
depotdata, lokale stier eller konkrete måleresultater i repoet.

Gjeldende akseptanseomfang: GUI-001–043 og NAV-01–54 (43 GUI- og 54 NAV-krav).
Ingen punkter lukkes på grunnlag av vellykket forhåndsinventar alene.
Tidligere milepæler og matriser beholdes.


## Etter a62 – adaptiv ressurs- og ytelsesstyring

GUI-044/045 supplerer GUI-031/035–037. Vis hvilken lokal ytelsesprofil og
hvilke målinger som faktisk brukes, uten å endre kjøreprofil eller deljobbvalg.
Brukeren skal kunne avbryte frivillig måling og fortsette ordinær kjøring.
Ukjent ytelse er ikke null eller sikker hastighet. Test ulike Source-,
Work- og tempvolumer, begrenset RAM, endret maskin/lagringsoppsett,
oppdatering av resttid og begge modi. Se samlet backlog YT-01–08 og
indeksarkitekturen. Gjeldende omfang: GUI-001–045 og NAV-01–54.
Ingen nye krav lukkes; de blokkerer ikke pågående praktisk a62-test.


## Praktisk GUI-oppfølging fra v0.3.0-a8 til a12

| ID | Arbeidsflate og krav | Status |
|---|---|---|
| GUI-052 | Analyse/PUID: redundant inngang fjernet i a9; gjenstående navn på PUID-/filutkopieringsknapp avklares ved helhetlig finjustering. Lesbare kolonnebredder, justering og husket visning i alle tabeller; bruk tilgjengelig bredde. MIN som standard er akseptabelt; automatisk MAX på widescreen er ikke besluttet. | Kontroller / åpen finjustering |
| GUI-053 | PUID: én modusavhengig knapp på samme handlingsrad for enkeltfiler og formatopptelling; behold utvalg og filter ved retur. | Rettet i a12 – praktisk grunnflyt observert; full akseptanse gjenstår |
| GUI-054 | PUID: fremdrift øverst med fargede statusfelt, faktiske tellere og medgått tid også i MIN/MAX. A11 viste fremdrift nederst; a12 flytter den opp. Test alle faser, feil og avslutning. | Rettet i a12 – praktisk grunnflyt observert; full akseptanse gjenstår |
| GUI-055 | PUID: synlig avkrysset utvalg, tydelig forskjell fra markert rad; unngå utilsiktet medkopiering fra tidligere valg og vis nøyaktig antall ved bekreftelse. | Åpen |
| GUI-056 | Oversikt: vis lagret A270/A280-status etter ferdig jobb og gjenåpning, uten å blande den med faktisk ny indekskontroll. | Rettet i a8, praktisk visning observert; regresjonstest videre |
| GUI-057 | Helhetlig layoutgjennomgang i alle vinduer (navn, plassering av kontroller, panelstørrelse, DPI, små skjermer og widescreen). Behold funksjonalitet og brukerens mulighet til å justere. | Åpen – senere finjustering |

Se [PUID-kopiering](../quality/NOARK5-PUID-OVERSIKT-KOPIHISTORIKK.md) for
detaljert funksjonskontrakt. Klassifiseringsregister og manuell offisiell PUID
er fag-/datakrav, ikke bare layout; følges i konsolidert backlog og
[formatklassifisering](../quality/NOARK5-KONTROLLNIVAER-OG-FILFORMATER.md).


## Oppfølging v0.3.0-a13

| ID | Arbeidsflate og krav | Status |
|---|---|---|
| GUI-058 | Supplert formatoversikt i PUID-vinduet: original, tilordnet, omklassifisert ut og supplert; søk, åpning av supplerende gruppe, retur til original, tydelig at ordinære kopivalg gjelder original. | A13 levert, praktisk MIN/MAX, omfang og gjenåpning gjenstår |
| GUI-059 | Direkte manuell PRONOM-tilordning og eksakt masterovergang med begrunnelse/proveniens, valgt omfang, avbrudd og lesbar historikk. | A13 levert på DWM-siden; praktisk test og DAKM-publisering gjenstår |
| GUI-060 | Kopifremdrift: behold toppstatus fra a12; vurder målt hastighet og resttid når tilstrekkelig målegrunnlag foreligger. | Senere finjustering |

Ingen faktisk uttrekksdata skal registreres i repoet. Kontrollér i Windows
at markert rad, filtre og avkrysset kopivalg ikke forveksles (GUI-055).


## Oppfølging v0.3.0-a15

| ID | Arbeidsflate og krav | Status |
|---|---|---|
| GUI-063 | PUID: delvis resultat, verifisert/ønsket/feilet, nytt forsøk og direkte tilgang til kopilogg/feilliste fra sluttdialog. | Implementert; praktisk Windows-test gjenstår |
| GUI-064 | Felles kontekstuell loggvisning og eksport for alle operasjoner, inkludert tidligere PUID-eksporter og tidlige feil. | Delvis implementert a18; Windows og bredere operasjonsdekning gjenstår. |

## Oppfølging v0.3.0-a16

- GUI-035–037 / GUI-056: velg manuell godkjenning, automatisk start etter
  undersøkelse eller direkte start; ikke-modalt startvindu, tydelig A270/A280
  og fremdrift. Praktisk flerjobb-/Windows-akseptanse gjenstår.
- GUI-063: vis feilliste og nytt eksplisitt forsøk bare på feilede filer;
  kopihistorikk åpner logg, manifest, feilliste og målmappe. Test også
  null vellykkede, manglende gamle logger og reell kildeendring.
- GUI-052/057: MAX tilpasser panelbredder til tilgjengelig plass; manuell
  splitterjustering beholdes i vinduet. Praktisk DPI-/widescreen-test gjenstår.
- GUI-064: felles kontekstuell loggvisning på tvers av alle operasjoner
  er fortsatt åpen. PUID-kopihistorikk er første konkretiserte inngang.

## Oppfølging v0.3.0-a17 (2026-12-11)

- GUI-035–037 / GUI-049: felles ikke-modal vinduskjede og reservasjon for
  manuell kjøreplan, ordinær oppstart, indeksklargjøring, etterarbeid,
  ventedialoger og portabelt innsyn. Valgt jobb kan endres uten å lagre
  uendret Work på nytt i Enkel. Ny konkurrerende kjøring, sentrale
  jobb-/plan-/Setup-endringer og hovedvinduets lukking avvises mens
  kjeden eier operasjonen. Eksplisitte sikkerhetsbekreftelser beholdes.
  Praktisk akseptanse av alle innganger, skifte mellom ferdige jobber,
  separate Analyse-/KS-vinduer og to samtidige klienter er fortsatt åpen.
  Full GUI-049 (jobbvalg under faktisk ordinær motor-kjøring) er ikke
  løst av en reservasjon under planlegging/indeksklargjøring.
- GUI-057: Kopihistorikk hadde avkortet dato og målsti og uforholdsmessig
  brede tallkolonner; manuelt større vindu viste korrekte verdier.
  A17 innfører felles førstegangs dimensjonering, fleksibel tekstkolonne,
  kompakte tall, tooltip, lokal manuell bredde og reset i kopihistorikk
  og utvalgte indeks-/ressursvinduer. Samme krav gjelder alle nye flater.
  Helhetlig migrering av resterende tabeller, splitterlagring, små skjermer,
  Windows-DPI og temaer gjenstår.
- GUI-063: feillisteknappen deaktiveres ved fraværende/tom liste.
  Behold a15/a16 filvis retry og SHA-256, ingen omklassifisering pga kopifeil.
- Historisk Detaljer-lukkefeil: behold Qt QDialog.done-kontrakten, test
  reject, X, Escape, done etter worker og opprydding. Praktisk test i
  koblede hovedvinduer gjenstår.
- GUI-064: felles kontekstlogg fortsatt åpen (foreslått a18).
- Testoppfølging 2026-12-12: fire eldre a61-rutetester brukte modal
  `exec()`-testdobbel og traff den nye Qt-vindushjelperen uten PySide6.
  Testdoblene er tilpasset a17-kontrakten, inkludert utsatt
  inspeksjonsstart etter reservasjon. Native a61-test kontrollerer nå
  faktisk A270-veksling, også for en profil der A270 allerede er valgt.
  Rutetestene skal bestå uten Qt;
  native Qt-tester kjøres separat når PySide6 finnes. Ingen endring i
  produksjonskode eller versjon; ny full Windows-test gjenstår.


## Oppfølging v0.3.0-a18 (2026-12-12)

- GUI-064: hovedverktøylinjens Kontekstlogg, eksakt jobb-/run-/operasjonsfilter,
  lokal klientdiagnostikk og ny eksport; fra Kopihistorikk og kontekstmeny
  på Kjørelogg i Kjøreløp. Bruk a17-vindus-/tabelltilpasning.
- GUI-008/050: UTC i data, lokaltid i visning; fristilt kontekstlogg må
  ikke følge en annen jobbliste eller gjenbrukt jobbnummer.
- GUI-063: nytt forsøk av gjenværende feil fra tidligere ordinær
  PUID/UNKNOWN-eksport på samme register. Test ekte delvis/ingen verifiserte
  kopier, endret SHA, frakoblet mål, avbrudd og omstart.
- GUI-007/046/047/048/049: eksisterende kjøre-/checkpoint-/livstegnsmekanismer
  beholdt. Ny kontekstlogg skiller lagret status fra aktiv kjøring; full
  live- og flerjobbtest samt øvrige fristilte vinduer er fortsatt åpne.
- Recovery: test lagring med diskfeil, prosessavbrudd, gammelt midlertidig
  artefakt og nyere data fra annen klient. Ingen automatisk gjenopptak.
- Praktisk akseptanse før ferdigmarkering; se LOGGING-PROVENANCE og backlog.


## Oppfølging v0.3.0-a19 (2026-12-12)

- GUI-029/031–037/048/051/056. Test rask og full undersøkelse, endring av
  ett utvalg, avbrudd og gjenåpning. Kontroller samme anslag i Enkel og
  Avansert, fase, tid, livstegn, ukjent total og låst plan ved fortsettelse.
- Etterarbeid. Test gjennomgang, automatisk og direkte start med én sperret
  jobb mellom to gyldige. Kontroller én bekreftelse, sperretekst, rekkefølge,
  avslutning og separate Work-kvitteringer. Kontroller at frakoblet Work og
  historisk status aldri gir inntrykk av en aktiv skriver.
- GUI-060. Målt hastighet og resttid ved PUID-kopiering står fortsatt åpent.
- Gjenstår også praktisk akseptanse på Windows/SMB, høy DPI, klientbytte og
  selektiv ny behandling av utelatelser under samme policy.
- GUI-056, a19 testretting r01 (2026-12-12). Regresjonstesten for
  indeksdetaljer bruker nå samme pakkekontekst og observasjonsmodell som
  dialogen. Ved valg av én rad skal tidspunkt, rapporthash, indeksrevisjon
  og policymerknad tilhøre valgt jobb selv om den aktive cellen er på en
  annen rad. Null eller flere valgte rader skal tømme detaljfeltet.


## v0.3.0-a20 (2026-12-12) – filinnsyn, dekning og felles søk

- GUI-015/016. Felles lesing av registrerte logg-/manifestfiler, tekst og
  støttede PDF/bilder og ekstern kopiåpning for DOCX/XLSX i Resultater, kopihistorikk og Innsyn. HTML får
  avgrenset passiv visning. Ekstern åpning krever verifisert lokal kopi,
  bekreftelse og valgt/systemtilknyttet program for støttet format.
  Ukjent binærfil får egenskaper og mappeplassering. Praktisk Windows-
  test av filtilknytninger, låste midlertidige filer og DPI gjenstår.
- GUI-028/029/030. Dokumenttreff og statusrader kan åpnes via attest fra
  A280 eller eksakt objekt fra A37 med SHA-256/SHA-512. Valgt arkivdel
  avgrenser dokumenttreff via eksakte referanser; nivåfilter avgrenser
  objektkilden. Rot-XML-felt uten sikker kobling får ukjent treffantall
  ved disse filtrene. Test storfil, delte referanser og tilbakeflyt.
- GUI-029/033. Dokumentdekning for valgt jobb, avkryssede A280-jobber
  eller hele jobblisten via indeksstatus. Ukjente jobber og blokkerte
  oppføringer holdes separate. CSV av alle filtrerte sider per jobb og jobbutvalg
  uten tekst, eksplisitt mål utenfor Source/Work. Valgte terminale
  utelatelser med lagret hash kan klargjøres for nytt forsøk;
  original status/årsak beholdes, ordinær Fortsett kjører A280.
- GUI-015/028 / NAV-26–29. Direkte og eksakt overordnet A5/A37-
  merknadshistorikk i Innsyn, uten statusarv. Full samlings-/A50-
  historikk, komplett PUID-/innsynsparitet og portabel fulltekst/OCR
  står fortsatt åpne (a21–22, a31, a33).
- Akseptanse. Syntetiske regresjoner dekker blant annet fullside-CSV,
  ukjent dekning, endrede bytes, retry og faktisk Qt-utvalg. Full
  test.bat og praktisk Windows/SMB-akseptanse gjenstår.


## v0.3.0-a21 (2026-12-12) – faglig kontrolldekning

- GUI-018/023/026: ny inngang fra Analyse og Kanoniske resultatdata.
  Én kjøring per visning; filtrer på test-/metadata-ID, navn og
  utførelsesstatus. Direkte individuelt resultat og SHA-bundet åpning;
  behold separat kildestatus, faktiske måleverdier og faglig vurdering.
- Velg referanseversjon eksplisitt og se XSD-fasetter og DWM-register
  hver for seg. Historiske referanser teller ikke ekstra observasjoner.
- Åpent: full forekomst-/hierarki-/årsfordeling, samlings- og
  KS-vurderingsbinding, semantisk overlapp mellom motorene og integrert
  faktisk Saxon/KDRS-kjøring. Windows/Qt, storfil og nettverksdisk
  gjenstår som praktisk akseptanse.

### a22 – status for faglig inngangsoversikt / veiledet KS

- Faglig validering i Enkel/Avansert får samme inngangsoversikt med
  rapportidentitet, prioriteringer, nivå 1–9 og sammenlignbar arkivdel-
  tabell. Analyse inngang er bundet til eksakt valgt jobb/Work.
- Arkivdel- og avklaringsfilter i full KS, eksisterende ulagret-vakt
  og rullbar vurderingseditor. Oppdatering av validering etter lukking
  av KS; øvrige eldre vinduer skal oppdateres eksplisitt.
- Akseptanse åpen: små skjermer/DPI, samtidige vinduer, alle tidligere
  arbeidsflater, store KS-datasett, full relasjons-/bobletellingsparitet
  og M051–053/DAKM i representative uttrekk. Ingen automatisk
  godkjenning eller endring i Source.

### a23 – rapportarbeidsflate og depotbeslutning (GUI-021/027, 25–29)

- Implementert: eksplisitt mottaker, faglig rapportvalg og full frosset
  forhåndsvisning i eget vindu, side-/tekstblokknavigasjon og zoom,
  eksplisitt eksakt eksport, åpne faktisk rapportmappe.
- Implementert: mottakeravgrensning, klientlokalt husket mål, enkel
  Small/Medium/Full header, arkiveiers spørsmål/svar/bekreftelse og
  formell depotbeslutning i eksisterende registre.
- Automatisert syntetisk mottaker-/revisjons-/historikktest. Praktisk
  Windows/Qt, skjerm/DPI, stor rapport, mottakerkontroll og gjenåpning
  er fortsatt åpne. Full METS-/logo-/brevprofil, valgte dokumentvedlegg
  og skjerming/gjennomgang av tekniske rådata videreføres; ingen
  automatisk deling eller journalføring.


### a24 – global skriftstørrelse og diskregister

- [ ] GUI-065 (H, 2026-12-12): A−, A+, A0 i Enkel og Avansert,
  Ctrl+pluss/minus/0 også i åpne Qt-vinduer og dialoger. Gjeninnfør
  samme trinnvise globale prinsipp som eldre GUI/SIARD FontRegistry
  (offset -3 til +8), uten å endre farger eller lokale rapportzoomer.
  Husk offset per bruker i Qt-innstillinger, ikke i jobbliste/Work.
  Oppdater font, lokale eksplisitte fontstørrelser, QSS og layout; behold
  manuelle kolonnebredder. Praktisk akseptanse: tabeller, menyer, verktøylinjer,
  dialoger som allerede er åpne eller åpnes etter endring, tre temaer,
  lokal zoom, DPI og restart. Faste dimensjoner og native Windows-dialoger
  kan trenge særskilt tilpasning; gjenstår å verifisere.
  Status a24: første felles Qt-implementasjon, native akseptanse åpen.
  DWM_SAFE_MODE omgår den nye globale Qt-hooken.
- [ ] GUI-066 (H): diskregister fra Eksisterende jobber i begge modi.
  Status, volumidentitet, kapasitet, leveranser, inventarhistorikk,
  sidevis fildetalj og eksplisitt katalogimport/eksport. Bekreft samme
  fysisk volum før kobling av kandidat på annen klient; ingen automatisk
  endring av bokstav eller historiske stier. Test F/G, offline, nettverk,
  konflikt, avbrudd, flere jobber og gjenopptatt validering på Windows.


### a25 – fysisk arbeidsområde og verifisert overføring

- [ ] GUI-067 (H): egen ikke-modal arbeidsflate fra Start/Arbeidsområde
  og Eksisterende jobber. Velg eksisterende område/nytt mål, formål/profil
  og helt eller selektivt utvalg. Planlegg/hash før bekreftelse av start.
  Tydelig bytes/ledig plass, progresjon, avbrudd, delvis/feilet og nytt
  forsøk, lokal/mål-logg og målmappe. Ingen endret jobbstatus eller
  duplisert Work. Bruk a17-mutasjonsvern under aktiv worker.
- [ ] Praktisk Windows/Qt: små/store filer, Unicode/langsti, de fire
  formålene, nettverksbrudd, faktisk Robocopy /Z, manglende plass,
  endret kilde/mål, gjentatt forsøk, to klienter og ingen overskriving.
  Registrer eksisterende arbeid uten kopiering. Kontroller progress,
  logg, separate PREMIS-/antivirus-/fagstatus og global skriftstørrelse.

### a26 – Work-registrering og stabil brukerflate (2026-12-12)

- [ ] GUI-068 (H): unngå periodisk av/på av knapper og avkryssinger.
  Endre bare faktisk tilstand; respekter aktiv kjøring. Implementert for
  de berørte Enkel-/Avansert-kontrollene og A270/A280. Akseptanse IKKE
  bestått: på én klient veksler knappene «Kjør kontroll på nytt» og
  «Fortsett jobb (5/18)» i bredde uten endret jobbstatus; på en annen
  klient er fenomenet ikke observert. Kodeårsaken er ikke bekreftet.
  Videreføres som prioritert feil i a27, GUI-077.
- [ ] GUI-069 (H): LABEL skal følge registrering, jobbliste og Work.
  Ny jobb og godkjent oppdatering føres via eksisterende jobb-API, ikke
  et midlertidig GUI-navn. Test gjenåpning, planlegging, rapport og bytte
  av aktiv jobb. Ikke endre eldre kontrollresultater.
  Akseptanse fortsatt åpen: eldre jobb viser LABEL «n5-u-dok».
  Avklar kilden til LABEL og korriger via trygg, eksplisitt jobboppdatering
  i a27 (GUI-078); ikke gjett riktig LABEL eller overskriv evidens.
- [ ] GUI-070 (H): profilbasert, kompakt Work-velger med status/handling,
  eksisterende mapper, neste ledige aNN og full sti. Avgrenset lesing i
  bakgrunn; ingen automatisk opprettelse. Vis lagret jobbstatus kun fra
  sammenfallende definisjon/status. Ubundet kildeevidens er ikke tom Work.
  Test nettverk offline/tilbake, native mappevelger, DPI og laptop.
- [ ] GUI-071 (H): resultatnettleser bruker eksplisitt oppdatering fremfor
  QFileSystemModel-overvåking; ikke skjul Qt-advarsler globalt. Verifiser
  nettverksstabilitet og åpning av nye resultater på Windows.
- [ ] GUI-072 (M): beskrivende deljobbnavn inklusive ID, tydeligere
  ressurs-/forhåndskontroll og norske Work-bekreftelser. a26 første
  forbedring, bred dialogoversettelse og adaptiv ressursmåling gjenstår.
- [ ] GUI-073 (M): mottakslogg/sjekksum med eksplisitt forventet SHA-256,
  dokumentert tidligere operasjon, dato, utførende, verktøy og evidens.
  Faktisk checksum og eksternt oppgitt resultat må kunne skilles.
  Praktisk Qt-akseptanse og videre mottaks-/karanteneflyt gjenstår.

Alle punktene er implementerte delsteg eller akseptanse/restarbeid – ikke
merk dem som ferdig testet. Behold den kompakte a23-jobblisteflyten.

### a27 – Finn flere, individuell Work og a26-regresjoner (2026-12-12)

- [ ] GUI-074 (H): «Finn flere Noark 5-uttrekk» skal foreslå neste ledige
  kjøringsundermappe (aNN) per uttrekk når felles forslag er opptatt.
  Felles verdi er standardforslag, ikke et krav om samme mappe for alle.
  Vis kandidat, status, årsak og full faktisk sti. Ingen mapper opprettes
  ved søk eller valg; kontroller tilgjengelighet på nytt ved bekreftet
  import. Ikke overskriv en opptatt mappe.
- [ ] GUI-075 (H): individuell Work-velger per funnet uttrekk, også for
  rader med opptatt standardforslag. Velg eksisterende Work, neste ledige
  eller annen gyldig mappe per rad. For eksisterende Work, tilby gjenbruk/
  registrering av eksisterende jobb når Source- og jobbidentitet er
  verifisert via ordinær gjenoppretting. Behold UID, LABEL, historikk,
  resultat, kontrollpunkt og status. Ubundet kildeevidens, annen Source
  eller uavklart identitet skal ikke godtas som ny/tom Work. Konflikt
  blokkerer berørt rad, ikke øvrige gyldige uttrekk. Vis korrekt antall
  valgbare/valgte og støtt blandet import av nye og eksisterende jobber.
  Bekreft handlingene eksplisitt før import; aldri automatisk ny kjøring.
- [ ] GUI-076 (H): «Finn flere» bruker samme profilbaserte Source-
  gjenkjenning som enkeltvalg, også IKAMR content/_work der det er
  konfigurert som alternativ. Ikke endre normative kildekrav; kontroller
  forventet uttrekksinnhold og håndter flere plausible Source-mapper
  som et eksplisitt valg fremfor å gjette.
- [ ] GUI-077 (H): a26 flimring er fortsatt observert. Knappene
  «Kjør kontroll på nytt» og «Fortsett jobb (5/18)» veksler i bredde
  ved uendret jobbstatus. Undersøk konkurrerende oppdateringer, timer/
  signaler, synlighet, størrelsespolicy, størrelsehint og layoutberegning;
  etabler stabil geometri og tilstand, også ved gjentatt identisk
  oppdatering. Feilårsaken er ikke bekreftet. Test samme jobb/status på
  begge klienter, inkludert ventende kontrollpunkt, aktive/avbrutte jobber,
  skriftstørrelse, DPI og nettverksdisk. Legg inn regresjonstest for
  geometri og tilstand, ikke bare enable/disable. Ingen antakelse om at
  én klient uten symptom beviser retting.
- [ ] GUI-078 (H): følg opp eldre jobb hvor LABEL fortsatt vises som
  «n5-u-dok». Spor faktisk DIAS-/jobbgrunnlag og vis korrekt, dokumentert
  LABEL i Enkel, Avansert, jobbliste, planlegging og rapport. Ved manglende
  eller motstridende grunnlag tilby eksplisitt korrigering; ikke gjett
  eller endre historiske resultater. Test gjenåpning og jobbbytte.

Akseptanse a27: syntetisk flerjobbsøk med ledig/opptatt Work, alternativ
Source, korrekt og feil identitet, individuelle valg og bevaring av
eksisterende kontrollresultater; praktisk Windows-test på begge klienter.
Disse punktene er tillegg til planlagt YT-01–08, ikke implementert i a26.


### a27 – implementasjonsstatus 2026-12-13

GUI-074–076: forslag og individuelle valg levert. Gjenbruk er eksplisitt,
begrenset til profilens arbeidsområde og kompatibel job.json/status/UID,
med revalidering før innhenting. Om samme pakke har flere plausible Source,
velges én eksplisitt; ikke alle automatisk. Test reell mappedeling og klienter.

GUI-077: A15 skrev synlighet uavhengig av A39/A40; den tidligere A40-løsningen
gjaldt bare én jobb. A15 skrev også valgt-jobb-status til en etikett som A35
overskrev. A27 fjerner disse konkurrerende produksjonsoppdateringene,
bruker eksplisitt isHidden, idempotente settere og fontberegnet stabil bredde.
A24 eier Continue-tekst/status for valgt jobb, A39 batchsynlighet, A35 lås.
Avvent praktisk akseptanse på begge klienter; årsak til den konkrete
Windows-observasjonen er ikke bevist med reproduksjon.

GUI-078: bruk «Bruk lagret LABEL som jobbnavn» dersom lagret DIAS LABEL og
jobbnavnet avviker. Ved feil i selve LABEL må arkivaren korrigere metadata
eksplisitt i Info.xml – Les / endre. Nye METS-batchjobber får lagret LABEL.
Full verifisering av historiske rapporter og gamle regionale jobbdata gjenstår.

YT-01 delvis: CPU, ledig RAM og Source/Work-kapasitet vises etter undersøkelse.
Øvrige YT-krav holdes åpne, ingen ny parallell runner.

### GUI-079 – Work-forslag i steg 2 · v0.3.0-a28 (2026-12-13)

- [x] Vis effektiv Setup-profil, tilby lokalt profilbytte og «Finn Work-forslag».
  Skjul tom tabell og vis årsak og neste handling. Behold manuelt valgt Work.
- [ ] Windows: prøv feil profil med content/_work, bytt mens søket pågår,
  sjekk forslag og manuelt valg på laptop. Kontroller også frakoblet disk.

### GUI-080–084 – stabil oppstart og Work · v0.3.0-a29 (2026-12-13)

- [x] GUI-080: første lagringsvalg før ressursvurdering (ja/nei/avbryt
  i Enkel; påkrevd første lagring i Avansert). Skill lagringssti fra
  Source/Work-/jobb-/planidentitet. Én startkjede, ordinær preflight og
  ny godkjenning ved nytt ressursgrunnlag. Vis konkrete avvik; gi direkte
  tilbud om én ny vurdering for samme jobber uten endret status/kontrollpunkt.
- [x] GUI-081: behold valgt Work ved oppdaterte forslag. Vis aktivt
  godkjent utkast som registrering, ikke som fremmed Work. Verifiser
  eksplisitt åpnet metadatautkast mot fysisk mappeidentitet og kildebevis;
  ukjent eller annen Source forblir sperret. Oppdater etter registrering.
- [x] GUI-082 delvis: rask automatisk vurdering ved én jobb i Enkel under
  ordinær undersøk-og-godkjenn-modus når Setup tillater den; hovedknapp
  med valgte indekser og faktisk deljobbantall. A270 med gyldig rask
  vurdering er kjørbar etter godkjenning og preflight; A280 krever fortsatt
  sine faser eller eksplisitt direkte start. Begrens høyden på énrads tabell.
  Ikke åpne Analyse automatisk etter feil/hoppet over; eksplisitt åpning beholdes.
- [ ] GUI-082: ytterligere kompakt ressursvisning, norske deljobbnavn og
  optimal kolonne-/splittergeometri ved høy DPI og liten skjerm.
- [ ] GUI-083: stabil knappgeometri i steg 3, alle standarddialogknapper
  på norsk og korrekt skille mellom anvendt kjøreprofil og lagret fil.
  Retest nettverksmappeovervåking, LABEL og flimring på ulike klienter.
- [ ] GUI-084: mål omfang og forklar forskjellen mellom A100-inventar og
  indeksens rot-XML, kontroller faktorer, vurder RAM-varsel og tidlig
  dokumentmappe-preflight for eksakt operasjon. Nåværende generelle
  preflight kontrollerer uttrekkskjennetegn, ikke alle dokumentmapper.
  Ingen endring i Noark-regler eller produksjonsanslag er gjort her.

Akseptanse på Windows: ny ulagret og eksisterende jobbliste, Ja/Nei/Avbryt,
avbrutt filvalg, endret Source/Work/plan, bytte av jobb, flere jobber og
gjentatt startklikk. Test gjenåpnet, verifiserbart metadatautkast med
ordinær preflight uten å overskrive tidligere Work. Test A270 uten A280,
A280 med manglende anslag, og avvik i relevante filsignaturer. Syntetiske
regresjoner er lagt til; praktisk Windows-/Qt-akseptanse gjenstår.
