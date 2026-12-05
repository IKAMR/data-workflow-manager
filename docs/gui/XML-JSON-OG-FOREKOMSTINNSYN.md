# Felles detaljviser og forekomstinnsyn

Se [Detaljnavigasjon og innsyn](DETALJNAVIGASJON-OG-INNSYN.md),
[GUI-ToDo](../plans/GUI-TODO.md) og
[Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).

## Formål og avgrensning

A48 innfører en felles, skrivebeskyttet filviser for XML/XSD, JSON, JSONL,
NDJSON og vanlige tekst-/loggfiler. Den er et leselag, ikke en XML-editor,
valideringsmotor, faglig beslutning eller erstatning for tidligere evidens.
Ingen Source-filer eller lagrede kontrollresultater omskrives. Ingen ny
Noark-regel, KDRS/XPath-regel eller metadata-ID innføres.

Kildegrunnlag for implementasjonen: DWM `5692fae13caabf0313c8896d91b83ac61a4c0035`
(a47). A47s fulltestlogg er publisert med PASS: 5464 tester, 5420 bestått,
44 hoppet over, 0 feil. Ved semantiske Noark-endringer gjelder fortsatt
[Noark-kildepolicy](../NOARK-SOURCE-LIBRARY.md).

## Brukergrensesnitt

Analyse beholder de fem eksisterende hovedområdene og Alle delresultater.
Tidligere frittstående fullbreddeknapper samles i én handlingsrad:
Arkivstruktur, Noark 5-nivåer (Metadata og verdifordelinger, Individuelle
analyser/U1/U2), Dokumenter og filformater, Faglige vurderinger (inkludert
standardtekster, samlet status og gjenbruk) og Sammenlign uttrekk.
Eksisterende handlinger og jobb-/arkivdelskontekst gjenbrukes, ikke slettes.
Dette er første samordning, ikke full erstatning av Analyse-arbeidsflaten.

Detaljviseren har tre faner:

- **Originaltekst:** linjenummer, lesbar dekodet originaltekst, sidevisning,
  enkel syntaksfarge, søk i hele filen, første/forrige/neste/siste treffsegment
  og gå til linje. Lange linjer deles uten å miste tekst. Søk teller
  treffsegmenter, ikke alle tekstforekomster på samme linje.
- **Struktur:** sidevis neddrilling i XML-elementer/attributter og JSON-
  objekter, lister og verdier (JSONL med postens linje). Brødsmulesti,
  ett nivå opp, visning av valgt verdi og XML-/JSONL-linje der den er kjent.
  Lange verdier forkortes i strukturvisningen; originaltekst er autoritativ.
  JSON har ikke konstruert eksakt linjepeker. XML-visningen er ikke en
  komplett DOM for kommentarer, blandet innhold, DTD eller alle nodevarianter.
- **Kilde og integritet:** faktisk filreferanse, beregnet SHA-256, eventuell
  forventet SHA-256, tegnsett og eventuelle strukturbegrensninger.

I Metadata og verdier velges første synlige egenskap automatisk, eller
beholdes tidligere valgt egenskap når den finnes på den aktuelle siden.
Forrige/Neste skjules på tabeller med bare én side. Forekomstvinduet har
første/forrige/neste/siste forekomst i indeksens entydige rekkefølge på
tvers av sider, uavhengig av lokal kolonnesortering. Dobbeltklikk eller
Vis XML-linje åpner attestert Source-linje. Ved manglende felt er det
**eierens** linje som åpnes; flere faktiske forekomster kan dele linje.
Valg av egenskap på en annen side ved filter-/omfangsskifte, global
kolonnesortering og presis XML-node-/XPath-markering gjenstår.

Individuelle analyser viser lesbart måleresultat først og kan åpne deklarert
SHA-bundet resultatfil. Også for stor enkeltfil (a46s 32 MiB-grense for
materialisering av målefelt) beholdes deklarert kildepeker. Viseren sjekker
hash selv; utilgjengelig måleverdi blir ikke gjort tilgjengelig eller null.
Arkivstruktur kan åpne den valgte objektlinjen fra kildehash i objektindeksen.
PUID, dokumentavstemming og dokumentfilreferanser bruker fortsatt de
etablerte dokument-/objektarbeidsflatene. Full dokumentåpning i a52.

Veiledet KS og Arkade-inspektør rutes til felles viser for støttede
tekstfiler. Klassisk Resultatvisninger beholder fanene og viser tekstfiler
internt ved entydig Work. Kjøredetaljer gir sammendrag før filvalg; ved én
faktisk kjøring vises kjøringsdetaljer direkte, flere får eksplisitt valg
med lokal tid. Resultatstier velges fra det eksisterende eksakte
kjøringsregisteret. Eksisterende loggvisning beholdes. Historisk sti uten
attest betyr ikke at filen har de opprinnelige historiske bytene. Full
historikkattest, loggviserparitet og øvrige NAV-punkter gjenstår.

## Setup og lokal lagring

Setup → Detaljviser tilbyr separat, valgfri programfil for XML/XSD, JSON,
JSONL og tekst/logg/CSV. Intern viser er alltid standard. Ekstern editor
startes bare fra eksplisitt handling «Åpne kopi i valgt editor». Programfil
og kopisti er separate argumenter, ingen shell. Kopien verifiseres mot
bytene lest i viseren og skrives aldri tilbake. Originaler sendes ikke til
editoren. Lukk editorens kopi før detaljviseren lukkes. Midlertidig lokal
kopi slettes ved normal lukking; låste filer eller unormal prosessavslutning
kan etterlate midlertidige data, og krever eventuell lokal opprydding.

«Standard panelorientering» har Siste brukte (standard), Detaljer under og
Detaljer til høyre. Eksisterende QSettings per arbeidsflate og per
orientering beholdes. Fast standard brukes ved åpning; kan overstyres lokalt.
Preferanser lagres ved ordinær Setup-lagring, lokalt per bruker. De er ikke
en ny portabel Setup-JSON-kontrakt. Separat hovedvindusgeometri og bred
GUI-konsolidering står fortsatt åpent i GUI-017/a53.

## Teknisk kontrakt

`app/detail_viewer_v027_a48.py` autoriserer eksplisitt Work-relativ fil,
normaliserer Work-prefiks (inkludert Windows 8.3-alias), avviser traversal,
lenker og ikke-støttede filtyper, og leser/hasher de faktiske bytene.
Original Source åpnes via eksisterende `resolve_source_xml` og forventet
kildehash. Verifisert hash mot en objektindeks betyr ikke automatisk
historisk attest fra en tidligere kontroll. Endret Source avvises.
Kilder uten dokumentert forventet SHA-256 markeres som hashet ved åpning.

En avbrytbar, lokal temporær SQLite-lesemodell inneholder tekstsegmenter
og strukturrader, aldri eneste evidens. XML strømmes med lxml uten
nettverk/eksterne entiteter. Stor UTF-8-JSON strømmes med eksisterende ijson-
avhengighet; liten JSON leses avgrenset (8 MiB) med bevaring av duplikatnøkler.
JSONL leses postvis med avgrensning per post. Uleselig struktur eller
overskridelse av strukturgrense rapporteres, men komplett dekodet
originaltekst beholdes hvis den kan leses og kildehash stemmer. Ustøttet
tegnsett eller SHA-avvik stopper åpningen. Diskforbruk er proporsjonalt med
filens tekst og struktur; storfil-/ytelsestest med faktiske store uttrekk
må utføres før release. Ingen generell numerisk 32 MiB-grense for
originaltekstviseren. Lange enkeltverdier i treet er forhåndsvisning.

`gui_qt/detail_viewer_v027_a48.py` bruker en bakgrunnstråd med queued
finished-signal og join før ny oppgave eller destruksjon. Native Qt-test
må utføres. `gui_qt/detail_integration_v027_a48.py` utvider eksisterende
fabrikker og innganger. Ustøttede filtyper (rapport-HTML/PDF osv.) beholdes
på eksisterende ruter. KS lastes fortsatt ved eksplisitt åpning.

## Test og videreføring

Regresjoner: `tests/test_v027_a48_detail_viewer.py`,
`tests/test_v027_a48_detail_gui.py` og tidligere a46/a47-tester.
Praktisk akseptanse: syntetisk eller autorisert lokal jobb, metadata/journalstatus per arkivdel, naviger
første/siste forekomst og åpne XML-linje; åpne C19-JSON, prøv søk og struktur;
åpne Arkade-kilde fra KS og et historisk A210-resultat; test Setup og
orientering. Ingen ny hovedkjøring. Test begge modi før commit.

Status etter a53: a49 har første M-ID-kobling, a50/a51 har observerte
samlings-/objektvurderinger og rapportprojeksjon, a52 har dokumentåpning
for støttede typer og rot-XML-søk, a53 har valgfri dokumentfulltekst.
Ikke fullført: full GUI-/NAV-paritet, historisk hash for alle resultatfiler,
full strukturell XPath/forekomstmarkering, samlet søk, full tverrvisnings-
paritet, dokumentformatdekning, geometri og helhetlig GUI-konsolidering
(a54). Se [GUI-ToDo](../plans/GUI-TODO.md) og [NAV-kartet](DETALJNAVIGASJON-OG-INNSYN.md).
Pushet a48-fulltest er bestått; praktisk akseptanse og storfiltest må fortsatt
verifiseres per rute.
