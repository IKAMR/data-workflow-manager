# Faglig valideringsarbeidsflate

## a35 – parallelle arbeidsflater, XML og kontekstanalyse

Steg 6 er et selvstendig ikke-modalt vindu. Steg 5 kan brukes samtidig,
og dets periode-/årsinnsyn har samme diagrammer og matrise som 6;
objekt- og XML-innsyn kan åpnes fra 5 uten å endre 6 sin aktive rad.
Jobbvalg reserveres mens faglig gjennomgang er åpen. Dialoger under
hver arbeidsflate er eiermodale, og lagring verifiserer valgt Work/
rapport og eksakt KS-grunnlag. Åpne steg 6 på nytt henter eksisterende
vindu frem, ikke en ny faglig sesjon.

XML-søk bruker eksisterende A48 lesemodell, ingen ny kontroll eller
permanent indeks. Bare attestert arkivstruktur fra valgt Source når
inngangen er steg 5/6. Søk i eksakte XML-elementer og full verdi,
kombiner lokalt elementnavn eller QName, delverdi/eksakt verdi,
M-ID (eksakt versjonsbundet QName-sti fra A49) og entydig system-ID;
bare XML-elementer, ikke linjetelling eller antall funn. Treff kan
åpnes i lesbar nodekontekst, også ved minifisert XML. Originaltekst
er autoritativ; lesbar kontekst er avgrenset, ikke en XML-eksport.
Eksterne redigeringsprogrammer får fortsatt kun kopi.

Kontekstanalyse av valgte KS-kildeposter bruker eksakt lagret
objekt-ID, fil, SHA-256, støttet objektnivå og eventuell arkivdel.
Ikke rekonstruer enkeltobjekter fra en oppsummert rapport.
Saksansvarlig (M306), saksbehandler (M307), korrespondansepartens
saksbehandler, administrativ enhet (M305), avskrevetAv (M618),
flytTil/Fra (M660/M665), status, avskrivningsmåte, klasse og år er
separate observerte felt; dokumentflyt er ikke bevis for lederrolle.
Ukjent/flertydig og manglende/flere verdier er eksplisitte grupper.
Kildeposter, målets unike objekter, mapper og registreringer er
separate antall. Maks 1000 kildeposter i gruppeanalysen; større
populasjon merkes, enkeltfunn kan åpnes direkte. Maks 100 nye
kildeposter per bekreftet felles KS-merknad. Navn ikke i forslag,
ingen overskriving av vurderinger, ingen depotgodkjenning.

Kildesjekk: IKAMR/digital-archive-workflow commit
8d28e312e1e38af8cb93bfe05cecef11e09af34f,
`docs/kilder/noark/noark5/v{3.1,4.0,5.0}/schemas/{arkivstruktur,metadatakatalog}.xsd`.
A49 registerets eksakte feltstier for nevnte M-ID-er kontrollert i
alle tre versjoner. KDRS_Query master a68d809ee04c8aceb75976c668bf9746e26d67cb,
`doc/xml-queries_noark5_2026-05-26.txt` og U1/U2-varianter konsultert.
Ingen endring av normative kilder eller eksisterende Noark-tester.

## a34 – fra måling til kilde i kontekst

Hovedtall leder til riktig strukturelt nivå eller dokumentfilregister,
ikke en kopi av målingens tekst og rapportavtrykk. Bruk opprinnelig
valgt arkivdel. M-ID-sammenligninger grupperes, men hvert lagret antall
og hver referanseversjon beholdes. Oppgi uttrekkets deklarerte versjon
og merk registerverdier som ikke finnes i lagret sammenligning.

Katalogens aktuelle eksplisitte test/metric/value-set-kobling og
deklarert versjons XSD gir avgrenset feltstiforslag; dette er ikke
historisk kravdekning. A47 viser eksakte observerte forekomster, A49
referansen, A50 faglig vurdering og A8/A37 objektet. Ulikt kildeavtrykk
eller manglende kobling skal ikke åpne en antatt eier.

Kildesjekk for navigasjonskartet: IKAMR/digital-archive-workflow,
commit 8d28e312e1e38af8cb93bfe05cecef11e09af34f,
`docs/kilder/noark/noark5/v{3.1,4.0,5.0}/schemas/{arkivstruktur,metadatakatalog}.xsd`;
IKAMR/KDRS_Query master a68d809ee04c8aceb75976c668bf9746e26d67cb,
`doc/xml-queries_noark5_2026-05-26.txt` og U1/U2-varianter;
DWM `config/noark5/tests/xpath_catalog_2026_05_26.json` (a33,
blob 47c859b553e3e1c6e896c7ac24a31d2403f94007).
M300-dokumentmedium må i den aktuelle kdrs.c02-sammenligningen
søkes på dokumentbeskrivelse, ikke arkivdel. Ingen normativ kilde,
verdiliste, test-ID eller kontrollimplementasjon er endret.

## a33 – rett teksten, ikke vurderingen

Under Funn og vurderinger i steg 6: filter Alle, marker tidligere
vurdert individuell rad eller gruppe. Rediger individuell/samlet merknad
åpner tekstkorreksjon; Revurder faglig oppretter ny faglig hendelse.
Ved en tidligere samlet merknad rettes gruppens gjeldende medlemmer
samlet. Depoteditoren har Lagre tekstkorreksjon og Teksthistorikk,
uavhengig av lagring av faglig beslutning. Korrigert tekst oppdaterer
rapportgrunnlaget; avsender, status, periode og vedtak endres ikke.

## a32 – samtidig depotkladd og faglig innsyn

Fra steg 5/7 åpnes depoteditor som selvstendig vindu. Den kan flyttes til
annen skjerm mens det navigeres tilbake til faglig gjennomgang.
Omfang, rapport og gjeldende beslutning er bundet; ikke følg ny rad.
Steg 6 har «Rediger samlet merknad …» for tidligere vurdert gruppe og
«Vis kilde / forekomst …» (og dobbeltklikk) for lagret evidens.

## a31 – trinn 7, workshop

Gjeldende uttrekksvurdering vises i toppfeltet ved alle valg av omfang.
«Vis hovedvurdering …» velger hele uttrekket og Samlet faglig konklusjon,
viser ingress/hovedtekst, status og ev. formell beslutning; «Registrer
depotvurdering …» gjenåpner gjeldende innhold for eksplisitt ny revisjon.
Eksakt arkivdelvurdering vises separat. Ingen sikker arkivdeltilordning
er en funngruppe, ikke et beslutningsomfang.

Tabellbreddene følger innhold, faktisk viewport og DPI; panelene følger
tilgjengelig plass med manuelt skille og Tilpass paneler. Manuelle
kolonnevalg kan tilbakestilles via høyreklikk i kolonneheader. Tidligere
problematiske automatisk lagrede bredder i disse visningene nullstilles
ved ny a31-kontekst, og ny manuell tilpasning beholdes.

## v0.3.2-a30 – avgrenset rulling i trinn 6

Faglig gjennomgang beholder toppinformasjon, styring, nivåmeny og
bunnhandlinger i den eksisterende dialoglayouten. En global
scroll-reserve ved trang normalgeometri skal aldri overleve inn i
maksimert gjennomgang og skjule navigasjonen. De to høyre fanesidene
har lokal scroll-reserve ved trang plass; tabeller, tekst og splittere
beholder ordinær funksjon. Bunnfeltet kan brytes over flere rader ved
smal bredde eller større skrift. Ingen endring i behandling av omfang,
lagret faglig grunnlag, status, vurdering, rapport eller Source/Work.
Native akseptanse etter faktisk normal åpning, maksimering, begge
arbeidsveier og retur til trinn 5/7 gjenstår.

## v0.3.2-a10 – faglig status i Uttrekksoversikt

Når Merknader/depot er synlig, les eksisterende jobb-, rapport- og
profilbundet A12-indeks i den eide arbeideren. Velg bare én entydig
verifiserbar lagret revisjon: A12 validerer indeksen og dens kildehash,
A13 gir gjeldende per-funn-vurderinger. Les igjen ved kontekstbytte/
oppdatering og verifiser revisjonen før visning. Ved fravær eller flere
gyldige revisjoner vis ukjent og henvis til Faglige registreringer, som
fortsatt har eksplisitt arbeidsflyt. Ingen automatisk bygging.

Hele uttrekket inkluderer alle kildeposter; arkivdel har bare eksakt
system-ID-tilordnede poster. Separate A32-merknader, A13-grupper,
direkte vurderte kildeposter, mottakervalg, uvurderte restpunkter og
informasjon holdes adskilt. A24 formell depot-/periodevurdering arves
ikke til arkivdeler. Gruppemedlemmer vises inntil 100 i lesende detalj,
med eksisterende faglig arbeidsflate for full gjennomgang.

## v0.3.2-a1 – samlet avviksvurdering (QA-06)

r04: Samme vurderingskontrakt og datagrunnlag; kun dialogpresentasjon.
Samlet/individuell KS-editor og struktur-editor åpnes med felles
eierforankret vinduspolicy, manuell maksimering og gjenbruk av
normalstørrelse per rolle/skjerm/DPI. Vertikale splittere gir plass til
grunnlag og merknad uten å endre hvilke poster som lagres.

Bruker kan velge «Vurder avvik samlet (n)» i eksisterende trinn 6
med heluttrekk eller én entydig arkivdel, og eksplisitt status og
begrunnelse for neste inntil 100 uvurderte funn i gruppen. Alle fire
eksisterende KS-statuser er tillatt (akseptabelt avvik er ingen formell
godkjenning). Preflight viser total/ferdig/avklaring/ny, eksakt
kilde/revisjon/scope og valgte ID-er; revalideres under A13-skrivelås.
Individuelle DWM-medlemmer må ha direkte arkivdelkobling; ingen scope-fallback,
automatisk arv, overskriving av tidligere direkte vurdering eller
fordeling av uentydige funn. Ved avbrudd/delvis feil må ny pulje
bekreftes. En stor gruppe kan kreve flere puljer.

r03 (erstatter r02): Den komplette, verifiserte A12-indeksen kobler
ett entydig Arkade-sammendrag (N5.15/N5.22/N5.25) til samme
DWM-statusgruppe (M052/M053/M054) når versjonert regel, eksakt
statusverdi og antall samsvarer. Eldre inline-evidens inngår.
Dette er et eksplisitt faglig tema, ikke deduplisering av kontrollfunn
eller bekreftelse av samme objekter. Felles arkivdel- eller XML-linje-
binding er ikke nødvendig i heluttrekket, og ingen utledes. Ingen
arkivdelsfordeling. Ulike antall/verdier eller flere tvetydige aggregater
holdes separat. 19 DWM-forekomster og ett Arkade-sammendrag vises som
19 objekter, med Arkades status separat. Lagring og rapportsporbarhet
beholder 20 kildeposter. Valgt samordningsgrunnlag inngår i samme
SHA-verifiserte gruppehendelse; rapporten viser én merknad og begge
kilder. Tidligere individuelle hendelser overskrives ikke.

A13s eksisterende uforanderlige hendelser får additivt `group_review`
med felles pulje-ID, opprinnelig valgt antall, eksakt opprinnelig
gruppenøkkel, part (tom betyr heluttrekk), nivå og alvorlighetsfilter.
Hver hendelse er fortsatt bundet til eksakt funnnøkkel, rapport og
eventuelt Arkade-SHA, med eget historikk-/mottakervalg. En nyere
individuell vurdering av et medlem endrer bare gjeldende status for
det medlemmet; original puljehistorikk beholdes. Ingen ny database.

A13/A32s HTML-oversikt viser felles begrunnelse én gang per gjeldende
pulje valgt til mottakeren; alle detaljrader beholder teknisk funn og
lenke til felles merknad. CSV/JSONL inneholder fullstendige per-funn
data med gruppe-ID og opprinnelig puljeantall; kommentar gjentas der
for maskinlesbarhet. Aktuelt medlemstall kan være mindre ved avbrudd,
individuell endring eller mottakervalg. Ingen privat gruppekommentar
eller gruppe-ID i den andre mottakerens register. A33 og fremdrift
fortsatt per funn, ingen automatisk kravdekning eller depotvedtak.
Denne beslutningskontrakten erstatter a32s begrensning for eksplisitt
samlet handling; gammel avklarings-API beholdes. Native akseptanse åpen.

## a28 – avvik som arbeidsvei (QA-10)

- Trinn 5: velg arkivdel eller «Hele uttrekket»; Kvalitet og avvik,
  Funnvurdering, Periode og årsfordeling og Dokumenter og formater
  bruker samme eksplisitte omfang. Uentydig del skal ikke bli heluttrekk.
- Trinn 6: avviksveien bevarer funngrupper, filtre og vurderinger.
  Fanen «Arkiv og perioder» bruker eksisterende rapportfakta og
  årsgrafer. Full måle-/strukturarbeidsflate finnes fortsatt i
  strukturveien. Åpne dokumentreferanser/PUID ved behov.
- «Uten sikker arkivdel» bruker eksakt registrert KS-omfang, ikke
  tilordnet arkivdel eller hele uttrekkets vurderingsmål.
- Sjekkliste/METS i trinn 6 og 7 er eksisterende tverrgående
  depotarbeid. Noark 5-validering er selvstendig, og sjekklisten
  gir ikke automatisk depotbeslutning eller krav om 100 %.
- Trinn 7 og A32/A23 beholder rapportkrav og mottakervalg.
  Native ende-til-ende-akseptanse med virkelig Work gjenstår.

## a27 – dokumentregister og referanser (QA-04)

Nivå 0/8/9 viser verifisert A29-status, relevante referansetellinger, separat A210-inventar og lagrede Arkade N5.28/30/32/33/34. Arkade-resultater for hele uttrekket fordeles ikke på arkivdeler. Dobbeltklikk på A29-kategori åpner eksisterende detaljer med forhåndsfilter; samme kilde også ved manglende KS. Ingen ny test ved åpning. Reelt Work, native GUI og ytelse må fortsatt aksepteres.


## a26 – komplett kildebasert KS (QA-03)

- Kanonisk A220 kan inneholde maks 250 viste avvik per test, og
  a12 hadde en samlet 300-grense. For valgt depotbundet import
  strømleses nå hele normaliserte Arkade-kilden i eksisterende A8;
  A12 bygger full KS, ikke en union med forhåndsvisningen. Behold
  verifisert original, manifest, jobbidentitet og normalisert SHA.
- En preview er ikke en komplett rapport. Eksport går gjennom
  A13/A32/A23; alle kildefunn beholdes og mottakervalg styrer
  fortsatt faglige kommentarer. A33 bruker samme register.
- Identiske Arkade-funn beholdes som separate forekomster.
  Historisk nøkkel for første forekomst beholdes, ytterligere
  forekomster bruker kilde-/posisjonsbundet UID. Ny vurdering av
  en ekstra forekomst er individuell, ikke automatisk gruppegodkjenning.
  Nye Arkade-vurderinger har kilde-SHA; gamle hendelser beholdes.
- Syntetiske regresjoner for 299/300/301/10 000, duplikater,
  side/filter/gruppe, vurdering utenfor preview, ny import,
  avbrutt bygging og endret SHA. Praktisk native akseptanse gjenstår.
  Ingen normativ eller teknisk kontrollregel er endret.
- Mottakerdialogen presiserer at den gjelder faglige tillegg,
  ikke hele rapportens statistikk, avvik, hovedtall og vedlegg.

## a25 – gjeldende faglig rapport og mottakervalg

- Trinn 7 foreslår depot som mottaker; A32s verifiserte fagposter
  foreslås til depot, aldri automatisk til arkivskaper. Tidligere
  direkte KS- og sjekklistevalg beholdes; bruker kan endre utvalget.
- A23 fryser hovedrapport og vedlegg A–D for depot i samme
  rapportrevisjon. Faglige begrunnelser vises i hovedrapporten
  (avgrenset utdrag ved store registre), fullstendige registre
  ligger i samme pakke. Avvik, arkiv/arkivdeltall, år og perioder,
  ikke-valgt/sperret fagstatus og sjekklistestatus vises separat.
- Sjekklisten er ikke en Noark-kontroll eller en godkjenningsgrad.
  Eldre materialisert HTML viser egen teknisk og faglig status,
  jobblisterapporten er fortsatt teknisk/periodisk, ikke formelt
  depotvedtak. Ingen nye kontroller eller vurderingsregistre.
- Native kontroll: lagre og gjenåpne vurdering, velg rapport,
  les alle sider og vedlegg, endre grunnlaget og verifiser ny
  forhåndsvisning; kontroller at privat depotinnhold ikke følger KS.
  QA-03/04 og full praktisk QA-08/09-akseptanse gjenstår.

## a24 – depot- og periodevurderinger uavhengig av KS

- Autoritativ kilde er eksisterende Work-registre, ikke jobbens
  kjørestatus. Uttrekk/arkivdel bindes til rapportens SHA og unik
  system-ID. Perioderegisterets gamle v1-format bevares, med per-del
  run-binding på nye lagringer. Godkjent periode krever gyldige ytterår;
  gammel kandidat eller run vises som uverifisert.
- Egendefinert Work (f.eks. `dwm/a02`) har register under faktisk
  `noark5_reports/period_assessments`. Hvis kun tidligere feilplassert
  `dwm/noark5_reports/period_assessments` finnes innen dette Work,
  gjenbrukes dette uten flytting. Ved begge filer sperres lesing/
  skriving; ingen automatisk kombinasjon eller sletting.
- Full A33 er fortsatt førstevalg. Delstatus ved manglende KS eller annen
  faglig kilde er eksplisitt, med ukjente KS-/sjekkliste-/samletall.
  Lagret depot-/periodebeslutning kan leses og entydig beslutning kan
  registreres via eksisterende editor; komplett rapporteksport krever
  full verifisering. Sjekklisten og Noark-kontrollene forblir separate.
- Trinn 5 oppdaterer vurderingsfelt uten ny inventarlesing ved retur;
  trinn 6 oppfrisker faglig status etter lagring/spesialist; trinn 7
  og Analyse leser gjeldende registreringer. Avansert viser full
  begrunnelse, bruker og historiske periodesperrer. Ingen nye kontroller,
  register eller endring av original evidens.
- Test faktisk eldre Work og ny Work på Windows: registrer på uttrekk
  og arkivdel fra Avansert, se i trinn 5–7/Analyse, endre via Enkel og se
  igjen i Avansert, med og uten tilgjengelig KS. Gjenta for alle øvrige
  vurderingsfamilier og bekreft rapporten i a25.

## QA-08/10 – praktisk vurderingsintegrasjon (plan 2026-12-16)

Prioriter korrekt registrering, oppfriskning og lesing av eksisterende
vurderinger i Enkel, Avansert, Analyse, KS, PUID, trinn 7 og rapport.
Kartlegg faktisk aktiv editor/leser og omfang; registrering fra en
inngang må vises der samme vurdering gjelder. Separate tellere for
KS, struktur, perioder, sjekkliste, formell beslutning beholdes.
Ikke la et avvik i én projeksjon skjule andre verifiserbare data.

Den avviksorienterte veien starter med arkiv og arkivdeler med
hovedtall og år, går til avvik og relevante dokument-/formatspørsmål,
restpunkter og beslutning. Behold fri ekspertarbeidsbenk og strukturvei
med Neste/Forrige. Sjekklisten er generell, supplerer og erstatter
ikke uttrekksspesifikke Noark-kontroller. Ingen plikt til 100 % sjekkliste
før praktisk delakseptanse. Se QA-08–10 i [backlog](../plans/DWM-BACKLOG-CONSOLIDATED.md).

## Oppfølging etter a23 – QA-03–06 (planlagt)

Se [roadmap](../TODO-ROADMAP.md) og
[backlog](../plans/DWM-BACKLOG-CONSOLIDATED.md).

- **KS:** eldre 300-grense bekreftet i aktiv kanonisk innlastingsvei; a26 erstatter denne banen for verifisert depotbundet import (se ovenfor).
  Full sidevis kildetro KS, eksakte funn-/vurderingsidentiteter og
  rapportbar status for store populasjoner er releasekrav.
- **Referanser:** nivå 0/8/9 viser verifiserte A29-kategorier,
  relevante Arkade-kontroller og fysisk inventar separat; snarvei
  til eksisterende dokumentreferansedialog med eksakt filter der
  mulig. Utilgjengelig KS skal ikke skjule A29 og utilgjengelig
  A29 skal ikke skjule verifisert Arkade/DWM. Like totaler for
  beskrivelser, objekter og filer beviser ikke korrekte referanser.
  A29-observasjoner, rapporterte kontrollfeil og inventar teller
  ulike enheter. Skill verifisert null, ukjent, delvis og ikke relevant.
- **Journal/perioder:** arkivstruktur, løpende og offentlig journal
  som tre kilder med separate antall, datointervall og lesestatus.
  N5.59/60 er Arkades rapporterte utfall, I01/I02/H01–H07 er DWM-
  grunnlag med egen semantikk. Behold periodeskille og datofelt.
  Uleselig/manglende er ukjent, ikke null. Ikke konstruer eksakt
  dato der kun år finnes. Behold a23 årsdiagram og start/slutt-matrise.
- **Systematiske avvik:** avklar større gruppevurdering enn 20 nye
  funn med eier, gjenbruk register, bevar individuelle identiteter
  og historikk. Ingen automatisk lukking eller godkjenning.

Ingen normativ Noark-endring, kildeendring eller implementert
rettelse med denne dokumentasjonsoppdateringen.

## v0.3.1-a23 – PUID og perioder

Statistikkvisning uten A29 er read-only; verifisert A210/Work-register
gjenbrukes, ellers tilbys eksplisitt klargjøring. Manglende,
utdatert eller endret grunnlag er ikke lik null. A265 beholdes.
Periode og årsfordeling i trinn 6 har stolpediagram og separat
start/slutt-matrise for hele uttrekket og entydige arkivdeler.
Fem årskilder overlapper og summeres ikke; dokumentobjekt bruker
forelders opprettelsesdato. Oppgitt DIAS og arkivuttrekk.xml vises
separat. A33 viser eksakt faglig periodevurdering; lagring via
eksisterende editor etter identitets- og revisjonskontroll.
Ingen automatisk godkjenning eller kildeendring.

## Samlet faglig konklusjon – v0.3.1-a22 (MP-13)

CombinedReview beholder A33-tabellen og statusdetaljene. Hovedinngangene
Hele uttrekket og Uten sikker arkivdel / uttrekksfunn er eksplisitte.
Ni temaer bruker eksisterende projeksjoner og spesialistinnganger.
Uavklarte forhold er standard; tekniske tall, registrerte vurderingsmål
og mulig dekningsgrad vises separat. Lagret depotvurdering, begrunnelse
og eventuelt formelt vedtak med myndighet/journalreferanse/vilkår leses
fra A33s eksisterende A32-projeksjon. Ingen automatisk godkjenning.

Uavklart omfang bruker samme A33-regel om direkte entydig arkivdel som
statusberegningen. Arkade-kontekst alene tilordner ikke et funn i denne
populasjonen. GuidedReview åpnes låst til denne gruppen med eksisterende
Work-session, rapport og indeksfingeravtrykk; gruppe- og funnnøkler
brukes i eksisterende sidevisning og A13-lagring. Ingen grupperedigering
eller nytt register. Ingen gjetting av arkivdel eller heluttrekksfallback.
Sperrede registreringer leses i A33-detaljene. Uavklart omfang kan ikke
registrere depotvedtak eller eksportere heluttrekksrapport.
Alle øvrige vurderinger, mottakervalg og frosset A23-rapportprosess
beholdes. Endret grunnlag krever ny verifisering.

Akseptanse: MP-13 og MP-08 i GUI-ToDo. Syntetisk regresjon leveres;
Windows/Qt, store Work, faktisk konklusjon og rapportflyt gjenstår.

## Sluttkandidat – v0.3.1-a21

r02: praktisk rapportert objektstopp ved Klasse og for mange uthevede
snarveier. ObjectBrowserV37/A8 beholder valgt inngangstype under innlasting;
uavhengig objektnivåbytte i eksakt omfang, drilldown med rensede filtre
og retur til globalt utvalg. Tomt resultat forklares, ved uoverensstemmelse
med rapporten kan eksisterende indeks bygges på nytt etter eksplisitt valg.
Ingen endring av XML-tolkning, objekthistorikk eller tekniske kontroller.
Årsak på faktisk Work og native verifikasjon gjenstår. MIN/MAX utheves;
Utforsk objekter, Dokumentreferanser og Analyse følger ordinær profilfarge.

Ingen ny kontroll eller vurderingsmodell. PUID og sentrale returknapper
bruker samme navigasjonsfarge. Trinn 7 returnerer til sin faktiske inngang;
restpunktsgjennomgang tilbake til samlet vurdering. Syntetisk integrasjonstest
dekker aktuell strukturstatus/historikk, separat KS og depotvurdering, samt
frosset KS-rapport. KS-leser/målsjekk er simulert i denne test-fixturen;
Windows-test og praktisk ende-til-ende-akseptanse i GUI-ToDo gjenstår.

## Samlet rapportgrunnlag – v0.3.1-a20

Eksisterende A32-katalog projiserer siste hendelse per entydige
strukturmål, med nivå, målerad eller objekt/egenskap som egne familier.
Begrunnelse, status, kilde, SHA-256, observert verdi/status når lagret,
og antall tidligere revisjoner følger eksplisitt valgte rapportposter.
Tidligere hendelser beholdes i eksisterende editor/historikk; de
eksporteres ikke automatisk. Ingen ny vurderingsdatabase.

Nivå/målerad må matche rapport, omfang, målidentitet og Work-kildehash.
Objektvurderinger bindes til historisk XML-hash attestert i komplett
leveranserapport; ingen ny lesing av Source. Eldre objekthendelser uten
entydig arkivdel vises uten verifisert arkivdel; de tilordnes ikke
vilkårlig. Ny objektregistrering lagrer eksakt omfang når kjent.
Ugyldig eller endret grunnlag sperres, uten fallback til eldre vurdering.
Endringer i grunnlag eller registreringer ugyldiggjør gammel frosset
forhåndsvisning.

A33/trinn 7 teller aktuelle nivå-, målerad- og objektvurderinger og åpne,
ferdige og sperrede poster separat fra KS. Dette er ikke en dekningsgrad
for alle arkivobjekter. Åpne vurderinger kan velges eksplisitt til
rapport; sperrede poster kan ikke velges. Depotvedtak og KS forblir
separate. Mottakervalg og eksisterende eksportmekanisme gjenbrukes.
Native akseptanse gjenstår.

## Direkte strukturvurdering – v0.3.1-a19

Trinn 6 åpner vurderingseditor på nivå (0–9) eller entydig, kildebundet
målerad i Helhetsoversikt/Måleverdier (alle). Ingen vurdering ved
radmarkering/dobbeltklikk. Egen status, obligatorisk begrunnelse og
historisert bruker/tid. Lagre/neste går videre først etter bekreftet lagring.
Objekt-/egenskapsvurdering via eksisterende A8-arbeidsflate, samme editor
og statusvalg; eldre annotation_type/feltidentitet bevares.

**Lagring og binding:** eksisterende rapportbundne `depot_annotations.json`,
additivt assessment-felt (`dwm.structure-assessment.v1`), identitet
avledet av Noark-versjon, nøyaktig arkivdel eller hele uttrekket,
nivå eller måleelement (gruppe, etikett, test-ID, nivåbinding),
Work-relativ kilde og SHA-256. Verdier, sortering og formatering inngår
ikke i identiteten. Identiske/ambivalente rader uten entydig identitet
sperres. Ved lagring verifiseres rapportrevisjon, valgt kildehash,
brukeridentitet og sist leste vurderingshendelse. Tidligere historikk
overskrives ikke. A29-referanseobservasjoner leses direkte fra den
allerede verifiserte databasen og får samme indekskilde/SHA.
Ingen registrerings- eller indeksbygging ved åpning. Ikke-kildebundne
metadata/avstemmingsrader: bruk nivåmerknad eller spesialist.

**Status:** de fire eksisterende KS-vurderingsbetegnelsene gjenbrukes
som faglig språk; struktur har også «Ikke akseptabelt – krever oppfølging».
KS-funn lagres som før i KS-hendelser, ikke som en ekstra strukturmerknad.
Vurderinger av nivå, målerad og konkret objekt er forskjellige mål, ikke
automatisk arvede eller aggregerte vurderinger. Strukturfremdrift teller
bare aktuelle vurderbare nivå-/måleelementer, ikke kravdekning eller
depotbeslutning. Periode/antall og Journaler/sammenheng er fortsatt tematiske
lesevisninger. Samlet rapportgrunnlag for strukturfaglige merknader
er a20; ingen påstand om full rapportdekning i a19.
Native Windows-akseptanse gjenstår.


## a10 – klargjort dokumentregister ved nye kontroller

A265 er etterbehandling av A210/Siegfried og kildeverifisert XML etter A260.
Nye relevante DWM-profiler inkluderer A265; eldre jobber beholdes uendret.
Lagret A29-register kontrolleres mot eksakt valgt evidens, og dokumentreferanser
og PUID gjenbruker eksisterende produkt. Manglende testgrunnlag og manglende
register er separate forhold; ingen ny Arkade-/Siegfried-kjøring, ingen
automatisk depotgodkjenning. A270/A280 er fortsatt valgfrie.
Se [etterarbeidskontrakten](../workflow/ETTERKONTROLL-OG-EVIDENSAVHENGIGHETER.md).


## Praktisk observasjon og status etter a9 (2026-12-15)

Et tidligere kontrollert uttrekk ble åpnet. A29-registeret var
først ikke klart, men ble klargjort fra lagret Siegfried og kildeverifisert
XML ved eksplisitt valg i a8; PUID MIN/MAX viste deretter innhold.
Etter a9 viste trinn 6 også Arkade Noark som lagret kontrollgrunnlag og
A29 som verifisert ved innlasting. Referanseavstemmingens kategorier
ble tilgjengelige i arbeidsflaten. Dette er brukerens praktiske observasjon
av funksjonalitet, ikke en ny testkjøring eller full akseptansetest.
Grunnlagsfiler og identifiserende arkivinnhold for denne observasjonen beholdes lokalt; ikke-sensitive tall og eksempler vurderes etter AGENTS.md.

A9 retter to forskjellige forhold: A18 kunne avvise eksisterende
DWM-normalisert Arkade-rapport på grunn av rapporttypemarkøren; A29 er
derimot et eget avledet register som kan mangle selv om testene er kjørt.
Fremtidig planlagt klargjøring skal rette det siste uten å omkjøre
eksisterende gyldig kontrollgrunnlag. Se [etterarbeidsplan](../workflow/ETTERKONTROLL-OG-EVIDENSAVHENGIGHETER.md).

A29 teller ulike enheter: unike brukbare filreferanser, fysiske filer,
ekstra dokumentobjektreferanser utover én per fil, og alle observerte
dokumentobjekter i grupper med delt filreferanse. De siste to er ikke
samme mål. Gjentatt referanse er en observasjon, ikke automatisk avvik.
Ingen automatisk kobling til normativt krav eller faglig godkjenning.

A8-r04 ren gjenstart rapportert bekreftet. A9 målrettet utviklertest
98 tester (90 bestått, 8 hoppet over); bred Linux-test ikke bestått
(samme feilende testnavn som a8-r04 i dette miljøet). Full Windows-test
og full praktisk akseptanse for a9 er ikke bekreftet. Ingen reell
uttrekkskontroll kjørt i utviklingsmiljøet.

## Formål og versjonsstatus

Første implementasjon fra v0.3.0-a1, med v0.2.8 (`cc482aa7f95c53034763e25d041bc46885fb2479`) som baseline. [Valideringsstrategien](../plans/NOARK5-VALIDERINGSSTRATEGI.md) beskriver hele målbildet; denne filen beskriver faktisk innfasing og varige tekniske kontrakter. Tabellen nedenfor beskriver a1 som historisk utgangspunkt; avsnittene om videreføring beskriver a2 og a3. Det opprettes ingen ny normativ regel, kontrollmotor, rapportmotor eller lagret faglig statuskode.

### Tilgjengelige arbeidsområder

| Område | a1 |
| --- | --- |
| Inngang | Faglig validering fra Enkel oversikt, Avansert verktøylinje og Rapport-meny. Eksisterende arbeidsflater beholdes. |
| Nivå 0 | Hovedtall fra lagret depotrapport / A46, separate DWM- og Arkade-kontrollposter, KS-funntall, faglige registreringer, avstemminger og lagrede årsfordelinger. Standardfilter Alle; manglende kilder vises eksplisitt. |
| Nivå 1 og 2 | Rapportert identitet, arkivdeler, lagrede individuelle måleverdier, U1/U2-dekningsstatus, kildeinnsyn og tilgang til eksisterende metadata-/vurderingsdialog med valgt omfang. |
| Nivå 3–9 | Samme navigasjon med tilgjengelige A46-måleverdier og dekning. Komplett egenskapsorientert kontekst, metadata og kontrollkobling er videre arbeid. |
| Felles filtre | Alle, Problemområder, Feil, Advarsler, Må undersøkes, Merknader, Manglende grunnlag, Teknisk OK / samsvar. Disse er visningsvalg, ikke nye faglige statuskoder. |
| KS-funn | Sidevis lesing av eksisterende KS-indeks fra nivå 0. Eksakt arkivdel-ID og teknisk alvorlighetskode; ukjente koder kan undersøkes. Ikke automatisk objekt-/nivåbinding av alle eksterne funn. |
| Faglige vurderinger | Vis eksisterende status og bruk etablerte metadata-/objekt-/samlingsvurderinger og KS. Nye faglige registreringer gjenleses med Oppdater grunnlag. Ingen automatisk vurdering eller godkjenning. |
| Kildeoppslag | Gjenbruk av A49-katalogdialog for 3.1/4.0/5.0, også jobb-uavhengig. Komplett pedagogisk løype, konkrete PDF/DOCX/XSD-ankre og toveis kravdekning gjenstår. |
| Hovedfaser | Innhold er aktiv i a1. Leveranse, Sammenheng, Periode, Godkjenning og Rapporter er synlige, deaktiverte framtidige faner. Eksisterende Resultatvisninger og Kvalitetssikring kan åpnes separat. |

## Kode- og kildekontrakt

- `app/validation_workspace_v030_a1.py` er en presentasjonsmodell over eksisterende tjenester. `gui_qt/validation_workspace_v030_a1.py` er den native arbeidsflaten. `gui_qt/__main__.py` installerer inngangene etter de etablerte v0.2.7-runtime-hookene. Kode for kjøring, jobbplanlegging, indeksering og eksisterende arbeidsflater er ikke erstattet.
- Inngangen bruker `DwmWorkbenchAPI.planning_targets()` som eksisterende, uforanderlig jobbvalg med faktisk `job_uid` og effektiv Work. `JobView` fra `job_details()` har ikke UID-felt; bruk ikke denne modellen som identitetskilde. Avvis kladder, frakoblet Work, andre profiler og tvetydige jobbvalg. A46 verifiserer fortsatt UID mot Work/job.json og rapport/evidens. Tilbakegang til eksisterende arbeidsflater krever fortsatt uendret valgt jobb, jobbliste og Work.
- A46 (`app/individual_analysis_v027_a46.py`) binder valgt jobb, rapport og normal A130-master til kanonisk SHA-256-evidens. Måleverdier og omfang kommer fra A46. Brukerens første åpning bruker eksisterende Analyse-rapportvalg; valgt revisjon og SHA vises. Oppdater grunnlag foretar et nytt eksplisitt rapportvalg. Endret rapport under lesing avvises. Ikke les en ny master bare fordi den ligger i en nyere mappe.
- A18 (`qa_control_coverage_v023_a18`) skiller DWM og Arkade. Kanonisk KS-snapshot har ikke alltid A18; ved behov brukes den eksisterende lagrede Work-snapshotleseren med eksakt valgt rapport. Dersom ekstern evidens ikke kan leses, beholdes bare verifisert DWM-grunnlag der dette er mulig. Ingen summert PASS, planlagt kravdekning eller faglig godkjenning.
- A12 paginert KS-indeks og A33/A51 samlet faglig status gjenbrukes. Ved første lesing kan de eksisterende tjenestene bygge en avledet, fullstendig KS-indeks i Work. Ingen ny autoritativ database. Sidevis utvalg leser indeksen med SQLite read-only; bruker entydig `archive_part_id` som A33. Kilde-ID, funnnøkkel og eksisterende fagstatus kontrolleres. Funn uten sikker arkivdelbinding forblir i heluttrekket. Ingen fordeling etter tittel eller linjenummer. Filtertreff telles i hele det relevante SQL-utvalget, ikke bare synlig side.
- Faglig status og teknisk resultat er ulike lag. Ikke tilordne faglige alvorlighetsgrader fra `ERROR`, `WARNING` eller metadatafordelinger. Ingen endring av `depot_annotations.json`, KS-hendelser, periodevurdering, sjekkliste, eller depotbeslutning ved bruk av de nye visningsfiltrene.
- Arbeidstråden brukes til kildeverifisering, analyse- og KS-lesing. Ved lukking under arbeid bes tråden om avbrudd og vinduet lukkes etter fullført opprydding. Enkelte eksisterende synkrone lesere kan ikke avbrytes umiddelbart. Ingen tvungen terminering. `QDialog.done()` skal ikke overskygges av callback-attributt.
- Metadata- og katalogdialoger bruker eksisterende A47/A49/A50/A51. Metadataåpning kan bygge avledet metadataindeks fra verifisert Source, slik eksisterende arbeidsflate gjør; ny teknisk testkjøring startes ikke. Noark-kilder styres av [Noark-kildepolicyen](../NOARK-SOURCE-LIBRARY.md). Ingen kildeversjon, kravregister eller XSD er endret i a1.

## Avgrensninger og videre akseptanse

- Faglig vurderingsstatus lagres fortsatt med eksisterende koder og redigerere. Gjennomgangsfremdrift per egenskap, kombinert faglig statusfilter, eksakt tverrgående problemgruppering, prioritering av kritiske faglige forhold og formell tidlig avvisning er ikke implementert.
- Nytt GUI viser lagrede A46-måleverdier, ikke et ferdig uttømmende Noark-metadataregister. Manglende eller avgrensede måleverdier, rapportstørrelsesgrenser, verifisert dokumentindeks og fullstendig KS-grunnlag er avhengige av de eksisterende lesernes kontrakter. Ikke fyll hull med null, heluttrekkstall eller antatte avvik.
- Direkte dokumentåpning, grafisk periodeanalyse, detaljert XSD- og sjekksumoversikt, dokumentavstemming, faglig kontekst i samme hovedvindu og innhold/rapport/leveranse som integrerte faser må videreutvikles. Ingen automatisk omkjøring eller AIP-produksjon.
- Praktisk akseptanse: åpne ferdig behandlet jobb fra begge modi. Kontroller positiv kontrollstatus, avvik og manglende grunnlag. Bytt filter/omfang og naviger nivå 0–9. Sammenhold Arkiv/Arkivdel med Analyse og U1/U2; sjekk null vs ukjent. Kontroller KS-side, kildeinnsyn, gjenlesing etter eksisterende faglig registrering, versjonsskifte i katalog, Avbryt og Lukk/X/Escape. Store uttrekk skal ikke kreve ny teknisk kjøring.
- Regresjonstester: `tests/test_v030_a1_validation_workspace.py`. Ren presentasjonslogikk og SQLite-filter, eksisterende syntetiske A46-evidensfixture, native Qt-livsløp. Full test og praktisk akseptanse skal gjennomføres i komplett repository. Ikke rapporter syntetisk eller delvis QA som ferdig praktisk validering.

## Utviklingshistorikk og backlog

v0.2.8 rettet konflikt mellom bakgrunnscallback og `QDialog.done()` (konsolidert backlog 32). Opprinnelig feilsekvens og fulltest rapportert bestått av releaseansvarlig. a1 innfører fundamentet for nivå 0–9, ikke en ferdig godkjenningsløype. Den tidligere a65-planen er bevart som backlog, men styrer ikke prioriteringen av ny valideringsflate. Videre arbeid følger [valideringsstrategien](../plans/NOARK5-VALIDERINGSSTRATEGI.md), [sjekklisten](DEPOT-SJEKKLISTE-OG-LEVERANSEDOKUMENTASJON.md) og [konsolidert backlog](../plans/DWM-BACKLOG-CONSOLIDATED.md). Behold historikk og dokumenter restarbeid.


## Videreføring av arbeidsflaten (a2)

A2 bygger på pushet v0.3.0-a1 (`21df0c5bd129138df4c1b1964acf72173da647df`). Praktisk gjennomgang av a1 har verifisert åpning, navigasjon nivå 0–9, hovedtall på nivå 1–8, avgrensning av arkivdel og videreføring av omfang til metadataarbeidsflaten. Dette er ikke full faglig akseptanse. Dokumentfilgrunnlag og Arkade-kontrolloversikt hadde synlige hull. Ingen ny teknisk kjøring kreves for å forsøke å lese lagrede resultater.

### Presentasjon og navigasjon

- Alle seks hovedfanene er synlige og kan velges. Innhold har den nye gjennomgangsflaten. De andre fem fasene viser uttrykkelig at integrasjonen gjenstår, og gir tilgang til etablerte Resultatvisninger og Kvalitetssikring. Ingen fase erklæres ferdig uten implementasjon.
- Helhetsoversikt er første visning; full tabell **Måleverdier (alle)** beholder a1-data, også duplikater mellom analyser, ukjente verdier og tekniske mål. Nye, mer kompakte sammendrag skiller motorstatus, måleverdier, funn og faglige vurderinger. Ved aktivt filter beholdes hele relevante radutvalget. Rå rad-/funn-JSON er tilgjengelig som eget detaljvalg; originalfiler åpnes med eksisterende evidensviser.
- Norske betegnelser brukes der semantikken er kartlagt. Ikke oversett ukjente interne navn med antatte betydninger. Små verdifordelinger kan vises i tabellen; sammensatte og avgrensede verdier vises i detaljpanelet med opprinnelig evidens tilgjengelig. Rapportsti og SHA vises via Rapportgrunnlag og verktøytips. Tittel er primær arkivdelbetegnelse, system-ID forblir den tekniske identiteten.
- Sammenligning av arkivdeler viser rapporterte mapper, registreringer, dokumentbeskrivelser, dokumentobjekter og status. Dobbeltklikk velger entydig arkivdel. Årsfordelinger gjenbruker `YearBarChart` og `annual_chart_data`, med alle fem separate dato-/volumserier og talltabell. Disse presenteres med Alle-filter; et alvorlighetsfilter innebærer ikke en ny filtrert årsopptelling.
- a30: Årsdiagrammet har fast tegnforklaring, Y-akse og rutenett; horisontal rulling flytter kun år og søyler. Akseverdier og legendebryting tilpasses font og tilgjengelig bredde. Serieidentitet, lagrede tall, periodematrise og kildeverktøytips er uendret. Native Windows-akseptanse gjenstår.
- Metadata og Vurderinger får egne underfaner. Metadata åpner fortsatt den etablerte A47/A50-dialogen med eksakt nivå og arkivdel. Vurderinger er samlet eksisterende status for valgt omfang, ikke et nytt nivåspesifikt register. Full innebygd metadata- og vurderingsredigering er senere arbeid. Forrige/Neste og alle eksisterende innganger beholdes.

### a32 – avklaringspuljer (QA-06)

Fra Funn og vurderinger i trinn 6: velg én arkivdel og
«Ikke vurdert», deretter «Avklar neste pulje». Gruppens størrelse
kan være større enn 100; hver eksplisitt bekreftede pulje
omfatter maks. 100 uvurderte forekomster. Neste valg følger
eksisterende stabil KS-rekkefølge. Før lagring vises arkivdel,
område, kilde/test/kategori, rapport-/indeksrevisjon, antall valgte
og uvurdert total, samt identitet på hvert valgt funn. Lange tekster
kan avkortes i forhåndsvisningen; originalen beholdes i KS.
Ingen automatisk behandling av de neste funnene, ingen arv uten
direkte arkivdelkobling og ingen blanding av test-/kildegrupper.

Status er **Krever avklaring**, som i a14. Hver forekomst får
et eksisterende append-only A13-event med begrunnelse, bruker,
tidspunkt, kilde-/rapportbinding og individuelle KS-/depotvalg.
Ingen tidligere aktuelle vurderinger erstattes av puljen.
A12 verifiserer alle valgte originalrader og full ledger før
lagring; valgt total/nøkler/revisjon kontrolleres på nytt under
Work-skrivelås. Full A12/evidens-SHA ved start og slutt, kildefil-
statuser og valgt rapport-/kanonisk revisjon før hver hendelse.
Feil/avbrudd rapporterer bekreftet antall; ved endret kilde er
tidligere hendelser fortsatt historikk knyttet til opprinnelig
revisjon, ikke automatisk aktuell vurdering. Ingen automatisk
rollback av publiserte hendelser. Neste pulje forhåndsvises på nytt.

A13-skrivere i oppdatert DWM deler OS-frigitt Work-lås utenfor
eventkatalogen. Publisering av komplett fsync-et JSON skjer
atomisk, uten å erstatte tidligere event, med eksisterende
Windows-retry. Staging utenfor eventkatalogen. Dette er koordinering
av DWM-skrivere, ikke vern mot eksterne filendringer eller eldre
DWM-klienter som ikke bruker låsen; ikke skriv samme Work med
blandede DWM-versjoner. A32/A33 og rapporter leser samme ledger;
frosne rapportpakker endres ikke. Ingen ny vurderingsstatus,
aksept/godkjenning, test-/XSD-/XPath-endring eller sjekklistekrav.
Ny gruppebeslutningskontrakt krever separat eieravklaring.
Native Windows og faktisk ytelse på store Work gjenstår.

### a31 – journal og eksakte perioder (QA-05)

I eksisterende trinn 6–7 skilles I01 (journalposter), C16
(journaldato i arkivstrukturen), H01–H07 (de to journalfilene),
I02 (lagret krysskontroll) og Arkade N5.59/N5.60. I02 bruker
opprettelsesdato for journalposter i arkivstrukturen, men
journaldato i journalfilene. Samme år er ikke nødvendigvis
samme dato, og like tellinger er ikke bevis for lik populasjon.
I02s lagrede status er ikke et nytt kontrollutfall.
DWM-råtestenes status beholdes også ved kilde-/kjørefeil;
manglende, ikke verifisert og gyldig tomt grunnlag skilles.
Arkade-meldinger vises fra verifisert normalisert import, maks.
25 per test med feil/advarsler først; full evidens beholdes.

Periodematrisen viser faktisk lagrede datofelt i C01/C02/C08/C14/C25
separat fra årsseriene. C01 viser datodelen av lagret ISO-dato/tid;
råverdien beholdes i detalj. Arkivdelens rader bruker bare entydig
system-ID og materialiserte mål. Dokumentobjektenes årsserie med
overordnet dato gir ikke egen eksakt objektperiode. DIAS og
arkivuttrekkets deklarerte perioder, faglig periodevurdering og
tekniske måleresultater forblir separate. Ingen endring i
A130, A210, A250, XPath, XSD, rapportgenerering eller vurderingsregister.

Kildegrunnlag for denne presentasjonsrevisjonen:
- DWM: `config/noark5/tests/xpath_catalog_2026_05_26.json`, i basis
  `29a304d5ac8eea8f9761a1be704a7cc06ef4ebda`, samt
  `noark5_workflow/analysis/xpath_test_engine.py`.
- Historisk KDRS Query: `IKAMR/KDRS_Query` commit
  `a68d809ee04c8aceb75976c668bf9746e26d67cb`, filene
  `doc/xml-queries_noark5_2026-05-26*.txt`, spesielt H/I i Standard.
  I02 i DWM er utvidet ut over historisk I02.
- Intern Noark-kildesamling: `IKAMR/digital-archive-workflow` commit
  `8d28e312e1e38af8cb93bfe05cecef11e09af34f`,
  `docs/kilder/noark/README.md` og versjonsvise
  `docs/kilder/noark/noark5/v3.1/`, `v4.0/`, `v5.0/` README
  og schemas/arkivstruktur.xsd, schemas/loependeJournal.xsd,
  schemas/offentligJournal.xsd. Versjonene holdes adskilt;
  dette er kildeorientering, ikke ny normativ XSD-/regelrevisjon.

Praktisk kontroll av faktisk lesefeil må gjøres i lokale logger/Work;
syntetiske regresjoner fastslår presentasjons- og evidenskontrakten,
ikke hva som forårsaket et avvik i et reelt uttrekk.

### Kontrollgrunnlag og dokumentinventar

`app/validation_presentation_v030_a2.py` supplerer den eksisterende a1-lesemodellen. Kanonisk A210-evidens, valgt A250-rapport og master er revisjonsbundet av A46. A2 forsøker å hente Arkade Noark-kontrollposter direkte fra A210s eksakte `arkade_noark`-referanse, med verifisert manifest, normalisert kilde og bevart originalhash; deretter brukes eksisterende A18-avstemming. Dersom A250 oppgir importreferanser eller KS velger en konkret import, kreves samsvar. Ikke bytt til en tilfeldig nyere import, og ikke bruk PRONOM som Noark-kontroll. Ved manglende evidens beholdes a1s alternative lagrede Work-leser og separat verifisert DWM-grunnlag der det er mulig.

A2 kan vise hele uttrekkets lagrede Siegfried-filantall og PUID-fordeling uten et ferdig A29-filregister: eksakt A210-statistikk, manifest, jobb-UID, Source-identitet, kjørings-ID, dokumentmappeomfang og statistikkavstemming verifiseres. Dette er historisk formatidentifikasjon, ikke en ny kontroll av filinnhold. Heluttrekkstall kopieres aldri til en arkivdel. Nivå 9 kan eksplisitt klargjøre eksisterende A29-register gjennom en avbrytbar arbeidstråd, uten ny Siegfried- eller A280-kjøring. Entydig arkivdelkobling vises som sådan, ikke som fullstendig fysisk inventar per arkivdel. Tilgjengelig A29-referanseavstemming vises separat. Kildehashavvik, manglende dokumentomfang eller ukjent referansegrunnlag vises fortsatt som utilgjengelig.

### KS-funn og faglig status

A2s Kontroller / KS-funn viser valgt omfang og filter, ikke en ferdig nivåspesifikk kontrolliste. Behold full enkeltfunnliste og sidevis navigasjon; ny gruppevisning teller funnposter etter kontrollkilde, test, M-ID, verdi og alvorlighet. Dobbeltklikk eller Åpne gruppe gir de faktiske funnene. For eksterne funn uten M-ID beholdes original melding som grupperingsgrunnlag. Ingen sammenslåing av unike objekter på tvers av motorer. Gruppene er en leseprojeksjon, ikke en ny samlingsvurdering.

A33s eksisterende, direkte arkivdelbinding og fagstatus beholdes. I tillegg kan Arkade-funn med eksakt eksplisitt `Arkivdel (systemID, tittel): <system-ID>, <tittel>` i original kildekontekst vises i den aktuelle arkivdelen. System-ID må være entydig i valgt rapport. Ingen binding basert på tittel, delstreng, testnavn, linjenummer eller flertydig kontekst. Dette er en kontekstbinding, ikke en verifisert kobling til et XML-objekt. Utvidede omfangstall skilles fra eksisterende direkte bindinger. Opprinnelig funnnøkkel, faglig status og kommentar gjenbrukes; ingen endring av vurderingshendelser eller KS-indeksens innhold. Funn uten binding er fortsatt tilgjengelige på heluttrekket. Direkte nivåhopp for DWM-AVLEVERING-M051–M054 bruker eksplisitt M-ID og støttet Noark-versjon; andre funn krever entydig etablert testkartlegging.

### Kilde-QA: historisk C15 og metadata-ID

C15s presentasjonsbetegnelser korrigeres, ikke XPath eller lagrede tall. `main_document_count` teller dokumentbeskrivelser under registrering med `tilknyttetRegistreringSom="Hoveddokument"`; `non_main_document_count` teller dokumentbeskrivelser der samme betingelse ikke er oppfylt. Det siste betyr ikke antall journalposter uten hoveddokument, og er heller ikke nødvendigvis bare vedlegg. DWM-katalogen `config/noark5/tests/xpath_catalog_2026_05_26.json` (blob `47c859b553e3e1c6e896c7ac24a31d2403f94007`) er sammenholdt med `IKAMR/KDRS_Query`, commit `a68d809ee04c8aceb75976c668bf9746e26d67cb`:

| Kildesti | Anker | Git-blob |
| --- | --- | --- |
| `doc/xml-queries_noark5_2026-05-26.txt` | C15, linje 341–365, særlig 362–363 | `f629b073c48ecf19ece748117f91277947303ed5` |
| `doc/xml-queries_noark5_2026-05-26_U1.txt` | Linje 184–185 | `0233fb5c9b1a9c28454c3ba93ebf745f80f81dfd` |
| `doc/xml-queries_noark5_2026-05-26_U2.txt` | Linje 75–76 | `051d3da8d247bca7d1629b08254116609778423a` |

Særskilt QA av M052/M053 mot M502/M503: Den eksisterende XSD-referansekatalogen `config/noark5/standards/noark5_xsd_metadata_reference.json` (blob `4c1d3007645a8c838cc339a67c33205240a7bf78`) har riktig mapping for alle tre undersøkte versjoner: `saksstatus` M052, `journalstatus` M053, `skjermingMetadata` M502, `skjermingDokument` M503. Normativt kildegrunnlag er kontrollert i IKAMRs kildesamling `IKAMR/digital-archive-workflow`, commit `8d28e312e1e38af8cb93bfe05cecef11e09af34f`, under `docs/kilder/noark/noark5/v<versjon>/schemas/`. Anker er de fire tilsvarende simpleType-navnene og elementdeklarasjonenes typekoblinger. Eksakte Git-blobber:

| Versjon | metadatakatalog.xsd | arkivstruktur.xsd |
| --- | --- | --- |
| 3.1 | `2620e5dc5544fabf8bc548566b20d54ac7bbbab9` | `4a4f5fecc912b193782d61c5e194b1f178d515ed` |
| 4.0 | `37f635e79c1ff88a4d7753f94e7f901bf5d5bfcf` | `85a9693b4780aefc4af640afe5913085c638efbb` |
| 5.0 | `0e381a644070583d7133f854aec9e6dbe7478fd0` | `0a6261fc7856886a1793830b9041ea266794e4c6` |

Det er ikke påvist feil i katalogens fire M-ID-koblinger. Ingen kilde-/registerendring. Ny versjonsbestemt regresjonstest skal kontrollere den faktiske oppslagsfunksjonen; praktisk GUI-verifikasjon gjenstår. Dette er en avgrenset kildekontroll, ikke full normativ kravrevisjon.

### Videre akseptanse og restarbeid

`tests/test_v030_a2_validation_presentation.py` dekker presentasjon, kildekontekst, gruppe-/omfangstelling, eksisterende funnidentitet, kildehash, C15, versjonsoppslag og native GUI. Sammen med a1-testene kjøres de i komplett repository. Lokal isolert QA dekker ikke de uendrede kildeintegrasjonene eller native Qt uten PySide6. Test spesielt hele uttrekket og en valgt arkivdel med både DWM- og Arkade-funn, alle filterskifter, gruppe og enkeltfunn, råvisning, evidens, årsdiagram, A29-klargjøring, vurderinger og samtlige hovedfaner. Ikke erklær praktisk retting av et tidligere ukjent filantall eller Arkade-utfall før valgt Work er kontrollert.

Gjenstår: komplett nivåspesifikk kontroll- og metadatakobling, bekreftet tverrkilde-samsvar på objektnivå, alle norske målebetegnelser, videre format-/integritets-/A270/A280-innsyn, full faseintegrasjon, praktisk ytelses- og DPI-akseptanse, samlet ajourføring av konsolidert backlog og CHANGELOG. Eksisterende backlognumre og statusregistre beholdes. Ingen beslutning om å skjule eller fjerne historiske data.

## Stabilitet, arbeidsflate og kompatibilitet (a3)

Grunnlag: pushet v0.3.0-a2, `1e019855b0635ede3368dda55e6e8da7d39cbe39`.
Praktisk a2-akseptanse har vist hovedtall, årsdiagram, lesbare eksisterende
KS-merknader, lagret A210-filstatistikk og entydig A29-arkivdelkobling.
Dette er delakseptanse. Arkade-kontrolldekning var fortsatt ukjent, og
flerjobb-indeksering ga en ny dokumentert Qt-oppstartsfeil. Det er ikke
bevist at gammel lagringsversjon var årsak til manglende Arkade-dekning.

### Implementert i a3 (praktisk Windows-akseptanse gjenstår)

| Område | Faktisk endring | Avgrensning |
| --- | --- | --- |
| P0 – flerjobb-indeks | `gui_qt/index_batch_v027_a54.py`: Qt-dialogens innebygde `finished(int)` overskygges ikke lenger; separat `on_worker_finished()` for `QThread.finished()`. Ved mislykket oppstart frigjøres ikke-startet arbeider, kontrollene gjenåpnes og feilen vises. Aktiv tråd må avsluttes sikkert. | Native test og reell start/avbrudd/fortsettelse på eldre og nyere Work må verifiseres; ingen endring av A270/A280-motorer eller hovedjobb. |
| Indeksdialog | Valgbar rad også fra avkryssing; detaljvisning bruker faktisk valgt eller entydig aktiv rad. Behold siste forhåndskontroll i detaljene; sluttstatus viser rapportert antall fullførte indeksoperasjoner mot valgt antall, feilet/avbrutt/ufullstendig separat. | Ingen garanti om full indeksdekning uten verifisert statusoppdatering. Valg endret krever eksisterende forhåndskontroll. |
| Felles lokale preferanser | `gui_qt/working_surface_layout_v030_a3.py`: gjenbruk A48 Setup-standardorientering (inkl. nytt automatisk valg for støttede flater), ny Setup-fane Arbeidsflate for autojustering og fontstandard. | Faglig validering er første nye konsument. Øvrige flater beholder etablerte valg; full utrulling gjenstår. |
| Faglig validering – geometri | Bruk eksisterende A57 `ModeGeometry`/`fit_normal` for skjermbundet lokal posisjon, størrelse, maksimering og synlig skjerm etter endret skjermoppsett. Første åpning bruker et avgrenset utsnitt av tilgjengelig skjerm. | Native fler-/bredskjerm og DPI må testes. Hovedvinduets geometri endres ikke. |
| Splittere og font | Lokal Følg Setup/Automatisk/høyre/under, Autojuster, A−/A+ med Ctrl+pluss/minus, Tilpass visning og Standardoppsett. Separate lagrede detaljer per orientering og underfane, navigasjonssplitter og selvstendig årstabell/diagram-splitter. Avgrenset automatisk rad-/kolonnetilpasning. | Manuelt justerte splittere/kolonner beholdes frem til Tilpass/Reset. Automatikk ved visnings-/størrelses-/fontendring, ikke ved hvert radvalg. Native font/DPI og ergonomi må aksepteres. |
| Nivåbytte | Husker sist valgte underfane per nivå i samme dialog; første valg har nivåtilpasset startfane. Forrige/Neste og direkte nivåhopp går til måleverdier. | Alle faner er tilgjengelige; årsdiagrammer viser omfangsserier, ikke filår. Ikke ny nivåspesifikk KS-motor. |
| Nivå 9 | Egen registerstatus i måleverdier/helhetsoversikt, avgrenset PUID-utdrag fra A29 som faktiske grupperader, PUID-tabell i Metadata. Beholder opprinnelig rå/komplett måleverditabell, A210-statistikk og etablerte PUID-ruter. | Ikke komplett filmetadata-/formatvurderingstabell. A29-utdrag kan være avgrenset; ikke påstå komplett PUID-dekning fra preview. Entydig koblede arkivdelfiler er ikke fullstendig fysisk inventar. |
| A29 | Synlig fase, målt filantall og medgått tid. Total vises ved verifisert sluttresultat; ikke bruk A210 som prosentgrunnlag for en mulig annen A29-kjøring. Norsk bekreftelse; gjenbruk gyldig register; fullført først etter lesing av valgt omfang. Behold sluttmelding i dokumentfanen. | Ikke ny Siegfried-/A280-kjøring. Verifisert total/prosent underveis, fullstendig A29 kontrollpunkt-/ETA-visning og felles fremdriftskomponent er senere arbeid. Avbrudd kan skje etter publisering av en gyldig avledet indeks; kontroller status på nytt. |
| Rapportgrunnlag | Vis konkrete lagrede lesefeil for KS, Arkade/ekstern kontrollavstemming og Siegfried; rapportformat/appversjon hvis oppgitt i rapport. | Ikke generell migrering eller lemping av hash-, jobb- eller omfangskrav. Den observerte manglende Arkade-kontrolldekningen er fortsatt åpen. |

### Ny P0-reproduksjon og krav

Fra den felles indeksstatus-/klargjøringsdialogen, velg A270/A280 for flere
ferdig behandlede syntetiske eller autoriserte arbeidsjobber, gjennomfør
forhåndskontroll og velg Start / fortsett valgte. a2 kunne feile før
`worker.start()` med `RuntimeError: Failed to connect signal "finished()" to signal "finished(int)"`.
Feilen kunne etterlate falsk avbruddsstatus og tomt detaljfelt. Rettelsen er
isolert fra tidligere `QDialog.done()`-feil i v0.2.8; ingen automatisk ny
kontroll eller endring av tidligere kjøringshistorikk.

Regresjon: `tests/test_v030_a3_working_surface.py` kontrollerer statisk
callback-navn, ren orienterings-/plassutnyttelseslogikk og PUID-projeksjon.
Native test bruker faktiske Qt-signaler/arbeidstråd med syntetisk etterarbeid,
mislykket start, avbrudd, dialoglukking, layout-/fontlagring, nivåbytte og
A29-sluttmelding. Den erstatter ikke komplett Windows-fulltest eller
praktisk testing med faktisk Work. Native test må ikke hoppes over ved
akseptanse av P0. Reproduser også original v0.2.8-lukkeforløp.

### Åpne oppgaver etter a3

- P0 praktisk retest på flere klienter: flerjobb A270/A280 skal faktisk
  starte, vise status, avslutte eller avbryte kontrollert og beholde tidligere
  fullførte hovedkontroller. Test både eldre og nyere lagret Work.
- Kartlegg den konkrete manglende Arkade-kontrolldekningen mot valgt A210,
  A220, A230, A250, importmanifest, normalisert/original hash og KS-kilde.
  Les Rapportgrunnlag; opprett versjonsbestemt leser bare når eksakt eldre
  kontrakt er dokumentert. Aldri anta at ukjent betyr ikke kjørt, eller bruk
  funnposter som antall kjørte tester. Ingen svekket evidensbinding i a3.
- Verifiser a3 GUI på liten skjerm/bredskjerm, flere skjermer, DPI,
  fontendringer, manuelle og automatiske splittere, nivå-/faneskifte,
  alle filtre og avbrudd/oppstart. Rull felles løsninger ut gradvis i Analyse,
  Resultatvisninger, KS, Innsyn og andre flater uten å miste funksjon.
- Videre nivå 9: integrer etablert PUID-/filflate med kategori, MIME,
  formatvurdering, faglig status, andel, fil-/objektinnsyn, full avstemming,
  integritet og indeksdekning A270/A280. Tydeliggjør dekning/utelatelser og
  ukjent/felles arkivdelbinding. Ikke bland A210 og annen indeksrevisjon.
- Nivå 0–8: mer balanserte faglige sammendrag, virkelige verdifordelinger,
  norske etiketter, presis nivåspesifikk KS-kobling, felles/ukjent omfang,
  cross-kilde-avstemming med unike objekt-/forekomstidentiteter, integrert
  Metadata/Vurderinger og eksisterende standardtekster. Ingen automatisk
  statusarv eller ny merknadsmodell. QA C15 og alle aktuelle M-ID-oppslag
  i praktiske visninger; a2s kildekontroll av fire felter var avgrenset.
- Fullstendig toveis Noark 5-opplæring/kildeoppslag 3.1/4.0/5.0, U1/U2- og
  kravdekningskart, resterende hovedfaser Leveranse/Sammenheng/Periode/
  Godkjenning/Rapporter, eksisterende sjekkliste, standardtekst og rapport-
  /mottakerintegrasjon. Tidlig stopp er faglig innstilling, ikke automatisk
  avvisning. Bevaring og faktisk AIP har separat akseptanse.
- Bakoverkompatibilitet: eget kart over app-/test-/evidens-/indeksversjoner
  og syntetiske kontraktfixtures. Bevar alle historiske resultater, original
  kontrollutfall, rapporthash og vurderinger; tilby kontrollert gjenbygging
  av avledet indeks eller eksplisitt begrunnet ny delkontroll ved reelt behov.
  Ingen påstand om støtte for alle historiske formater i a3.

Fortsatt gjelder [valideringsstrategien](../plans/NOARK5-VALIDERINGSSTRATEGI.md),
[GUI-ToDo](../plans/GUI-TODO.md) og [konsolidert backlog](../plans/DWM-BACKLOG-CONSOLIDATED.md).
Behold åpne eldre punkter til faktisk regresjon og praktisk akseptanse er dokumentert.

### Felles faglig inngangsoversikt (a22)

Fanen Faglig inngangsoversikt er standard ved nivå 0 i eksisterende Faglig
validering. Samme arbeider, jobbidentitet og rapport brukes i Enkel og
Avansert; Analyse har eksplisitt inngang, sperret dersom aktiv jobb,
job_uid eller Work ikke lenger samsvarer. Ingen tidligere faner eller
rapportfunksjoner fjernes. Nivå 1–9 viser eksisterende måleverdier med
kilde og SHA, ikke en ny kontroll. Dobbeltklikk navigerer til målenivå
eller entydig arkivdel. Arkivdelene sammenlignes for hele uttrekket;
hovedtall og faglig status gjelder valgt omfang. Statusfilter i tabellen
endrer ikke fagdata. Kildestatus og vurderingsstatus vises separat.
Ved feil/avbrutt innlasting skjules tidligere inngangsoversikt. Native
Qt-layout og praktisk arbeid på store uttrekk må verifiseres på Windows.

### a23 – Rapporter og formell beslutning

Fanen Rapporter viser til den etablerte KS-arbeidsflaten, der begge
rapporthandlinger nå åpner samme trinnvise, maksimérbare dialog.
Frosset forhåndsvisning skal være identisk med eksport. Velg mottaker
og faglig innhold, kontroller alle sider og vedlegg, bekreft eksport
og åpne den faktiske rapportmappen. Eksisterende KS/Resultatvisninger
er fortsatt autoritative for arkiveierregistreringer og depotbeslutning.
Formell beslutning for hele uttrekket er adskilt fra teknisk resultat
og vanlig faglig vurdering. Se fagrapportkontrakten og åpne GUI-punkter.


## v0.3.1-a3 – objektnære dokumentreferanser

A29 er en operativ avstemming, ikke en ny normativ Noark-test. Kildekontroll
mot IKAMR/digital-archive-workflow commit
`8d28e312e1e38af8cb93bfe05cecef11e09af34f`: v3.1, v4.0 og v5.0 hver for seg
under `docs/kilder/noark/noark5/<versjon>/schemas/`, `arkivstruktur.xsd`
(dokumentobjekt/referanseDokumentfil) og `metadatakatalog.xsd` (M218).
XSD-elementet alene beviser ikke at referansen matcher fysisk inventar.
Historisk KDRS Query er kontrollert i commit `a68d809ee04c8aceb75976c668bf9746e26d67cb`,
`doc/xml-queries_noark5_2026-05-26.txt` (dokumentbeskrivelse og dokumentobjekt).
Ingen endring av kildekrav eller historiske XPath-regler.

Ved eksplisitt A29-klargjøring lagres én detalj per berørt objekt (første
referanse ved flere, maksimalt 4096 tegn med forkortelsesmarkør), objektnummer,
arkivdel, dokumentbeskrivelse og XML-linje. Manglende fysisk match betyr
manglende match i det lagrede inventaret, ikke fersk filkontroll. Delt
filreferanse er observasjon. Unike manglende referanser og berørte objekter
er forskjellige måltall. Eldre indekser beholdes og vises ikke som null avvik.
Oversikt og nivå 8/9 viser samme valgte omfang. Bruker kan registrere manuelt
KS-funn gjennom eksisterende append-only register, med kilde, indeks-SHA,
rad, objektkontekst, valgt nivå og egen kommentar. Funnene vises under hele uttrekket og vurderes videre i
KS; automatiske A29-observasjoner er ikke automatisk A260/KS-funn.
Praktisk Windows-akseptanse, bredere M-ID-dekningsmatrise og systematisk
automatisk integrasjon av normative funn gjenstår.


## v0.3.1-a4 – integrert avviksvisning

Kildepostene i eksisterende verifisert KS-sideindeks (A12) er autoritative.
Avledet nivåvisning er skrivebeskyttet og bruker eksakt kilde + test-ID.
Arkade-rutene omfatter de 54 ID-ene i den eksisterende 2.13.0-katalogen
(`config/noark5/external/arkade5_test_catalog.json`, kildecommit
`40a32ee0ae84ddf44d1f3c35f1860567ca262733`). Ruting er tematisk,
ikke ekvivalens, normativ konklusjon eller verifisering av andre Arkade-versjoner.
N5.32 vises på nivå 8 og 9 selv uten A29. Tverrgående/ukjente funn beholdes
på nivå 0. DWM XPath bruker eksisterende A46-nivåkart; DWM-avleveringsfunn
bruker etablerte M051–M054-ruter. Hver kildepost telles én gang i Oversikt;
nivåvisninger kan overlappe. Null kildeposter er ikke dokumentert kravdekning.

Kilde-QA: Noark XSD per 3.1, 4.0, 5.0 fra IKAMR/digital-archive-workflow
`8d28e312e1e38af8cb93bfe05cecef11e09af34f` under
`docs/kilder/noark/noark5/<versjon>/schemas/{arkivstruktur,metadatakatalog}.xsd`.
M218 referanseDokumentfil er separat bekreftet i hver versjon; v5.0
har minLength, tidligere versjoner ikke. XSD-kontrollfeltet vises separat
fra M-ID faktisk rapportert av motoren. KDRS Query Standard/U1/U2 fra
`a68d809ee04c8aceb75976c668bf9746e26d67cb` og eksisterende nivåregister
brukes som historisk rutinggrunnlag; ingen nye normative regler.
Objekt-ID, linje, XPath og arkivdel vises kun fra lagret evidens, ingen
syntetisk XML-forekomst fra et testnummer. A29 vises separat i samme
arbeidsflate; operativ avstemming er ikke en ny KS-kilde og summeres ikke
med KS-funn. Utvalgt A29-observasjon kan fortsatt registreres manuelt.

Tellere, sidefilter og grupper gjelder valgt uttrekk/entydig arkivdel,
og bruker full KS-indeks, ikke forhåndsvisningen. Direkte faglig vurdering
lagres med eksisterende A12/A13-skriver og opprinnelig funnnøkkel; samme
vurdering er synlig på begge nivåer og i KS. Ingen duplisering av funn
eller endring av kontrollstatus. Ukjent/manglende register vises som ukjent.
Windows-akseptanse, konkret Work, storindeksytelse og videre kravdekning gjenstår.


## v0.3.1-a6 – veiledet faglig gjennomgang

r04: Funnnavigasjon bruker move_finding, ikke QWidget.move.
Klientverifikasjon av vindusplassering og tilbakekomst gjenstår.

Utgangspunkt er a5-commit ee4ad2e5f81f2d823baa07720924afb3b0b2a094.
`app/professional_review_v031_a6.py` projiserer eksisterende A12-indeks
med eksakt rapport-/jobbidentitet, a4-nivåruting, arkivdelbinding og a13
vurderingshendelser. SQLite åpnes read-only, 50 rader per side, med
fullpopulasjonstall for valgt område og kildestatus. Grupper er kilde,
test-ID, M-ID, verdi, kildestatus og eventuell melding. Før lesing
verifiseres indeks og vurderingsledger med eksisterende tjenester;
lagring bruker eksisterende `save_existing`, ikke en ny vurderingsbase.
Ingen tverrkildesammenslåing eller gruppelagring. En funnpost kan vises
på flere nivåer uten at den telles flere ganger i helhet.

`gui_qt/professional_review_v031_a6.py` åpner én dedikert, maksimert
faglig dialog fra trinn 5 og beholder trinn 5 som returside. Strukturvei:
omfang og én objekttype om gangen, rapporterte nøkkeltall, måleverdier
på forespørsel, og eksplisitt åpning av etablert objekt-/formatvisning.
Avviksvei: grupper, enkeltfunn, status-/alvorlighetsfilter, rekkefølge,
forrige/neste, vurder/lagre og lagre og neste. Detaljer ved behov.
Ukjent dekning, kildestatus, faglig vurdering og teknisk gjennomført
holdes atskilt. Klientlokal QSettings lagrer bare visningsvalg og
funnnøkkel, bundet til jobb/rapport/indeks, ikke kommentarer eller
vedtak. Hopp over gir ingen vurdering. Lesing er avbrytbar etter
eksisterende tjenester; pågående KS-skriving må fullføres før lukking.

Begrensninger: eksplisitt spesialiståpning kan klargjøre eksisterende
avledede objektindekser; det startes ikke ny teknisk kontroll. Funnfrie
objekter vurderes foreløpig i eksisterende objektnotat-/vurderingsflater,
ikke med ny felles gjennomgangsstatus. Gruppegodkjenning, individuell
gjennomgangsdekning for alle objekter, komplett krav-/dekningmatrise og
trinn 7 er planlagt, ikke implementert. Native Windows/DPI og faktisk
storuttrekkytelse må verifiseres. Se roadmap og konsolidert backlog.


## v0.3.1-a7 – dokumentgjennomgang i Enkel modus

Trinn 6, strukturorientert, nivå 7–9: dokumentkjeden bruker rapportens
opptelling og separat A210-inventar der det finnes; heluttrekkets
filantall skal ikke kopieres til arkivdel. A29 referansediagnostikk leses
fra SHA-verifisert register bundet til samme Work/rapport. Ved første
passering per omfang leses kategoritall i arbeidstråden; visningen
opplyser om tidspunktet (ved innlasting). Oppdater grunnlag nullstiller
lokal cache. Ved manglende A29 vises utilgjengelig (ikke null); direkte
knapp kan klargjøre register etter eksplisitt valg. Eksisterende A29-regler,
evidens, originalsti og manuell KS-registrering er uendret. Ikke åpne
absolutte stier fra original-XML som lokale filer. Null i et verifisert
register betyr ingen lagrede observasjoner i kategorien/omfanget,
ikke normativ godkjenning.

PUID-tabell bruker samme kilde og profilhash som aktiv a5 KS-projeksjon.
Identisk PUID aggregeres over kilderader i den valgte PRONOM-statistikken,
format/versjon fra kilden eller profilens navn når kilden mangler navn.
Fagstatus hentes fra a13-hendelser med eksakt funnnøkkel; fravær av
påkrevd KS-post merkes som manglende grunnlag. Akseptert PUID krever
ikke automatisk KS-post. Hele uttrekkets statistikk vises ikke som
arkivdelens fordeling. Åpne/vurder fører inn i den eksisterende
funngruppen i trinn 6, ikke til et nytt vurderingsregister.

Kontrolldekning i trinn 6 viser eksistens av lagret motorgrunnlag og
fravær av lagrede KS-funn i valgt omfang/kildestatus separat fra
filtertreff. Full matrise per krav, versjon og hovedområde samt
dokumentobjektets størrelse/hash/formatavstemming er videre arbeid.

Kildekontroll for videreført feltkontekst: intern referansesamling
`IKAMR/digital-archive-workflow` commit
`8d28e312e1e38af8cb93bfe05cecef11e09af34f`,
`docs/kilder/noark/noark5/v3.1/schemas/arkivstruktur.xsd`,
`docs/kilder/noark/noark5/v4.0/schemas/arkivstruktur.xsd` og
`docs/kilder/noark/noark5/v5.0/schemas/arkivstruktur.xsd` er sammenholdt
med lokale Git-blobber og feltet referanseDokumentfil. A29 er en
operativ avstemming, ikke en ny XSD-/XPath-regel; ingen endring av
normativt innhold eller KDRS-regelgrunnlag.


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

**Historisk plan (erstattet av gjeldende roadmap):** a9 deklarert/observert periode, årsfordeling, journaler,
avskrivning, skjerming og endringslogg, samt utvidelse av kravkoblinger og
referanseavstemming. a10 samlet gjennomgangsdekning, restpunkter,
innarbeiding av objekt-/egenskapsvurderinger i faglig rapportgrunnlag og
trinn 7. Ingen automatisk depotgodkjenning. Windows-/Qt-akseptanse av
a8 med store uttrekk gjenstår.

Katalogen `config/noark5/standards/structure_fields_v031_a8.json` er
generert fra SHA-256-festede XSD-er i Noark-kilderepoets commit
`8d28e312e1e38af8cb93bfe05cecef11e09af34f` via
`tools/generate_structure_catalog_v031_a8.py`. Kun direkte elementpartikler
i sekvenser og direkte valg, ingen full XSD-kompilering. For objektets
XML-forekomster må eksplisitt verifisering utføres for hvert valgt objekt;
første verdier i gammel indeks gir ikke antall. Valg markeres som
betingede og det hevdes ikke kontroll av alternative grener.
Kvalifiserte/ukjente xsi:type uten entydig katalogbinding gis ikke
avledede feltkrav. Første referanseArkivdel-verdi kan slås opp eksakt i
objektregisteret, uten å konkludere om alle referanser.
Faglig status lagres via eksisterende depot_annotations.json med
objektidentitet og egenskapsnøkkel; ingen KS-godkjenning eller automatisk
arv til underobjekter. Vurdering av ny rapportrevisjon krever nytt grunnlag.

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

### a2/a3 – direkte strukturvurdering og periodeseparasjon

Ingen merknad er en eksplisitt faglig status for nivå, rapporterte
hovedtall og utvalgte beskrivende, kildeverifiserte telle-/fordelingsmål
med lagret OK/indeksstatus. Avvik, kontrollresultater, dokumentreferanser,
status-/formatobservasjoner og uentydig/manglende grunnlag er ikke
batchmål. Valg av nivå innebærer ingen vurdering av rader. Batch binder
valgte uvurderte mål til samme rapport og målidentitet, validerer
kilde-SHA og publiserer atomisk i eksisterende annotasjonsregister.
Ingen ny teknisk status, kravdekning eller depotgodkjenning.
Historisk KDRS-grunnlag i IKAMR/KDRS_Query/doc/
(xml-queries_noark5_2026-05-26.txt, _U1.txt, _U2.txt; blob-ID-er
f629b073c48ecf19ece748117f91277947303ed5,
0233fb5c9b1a9c28454c3ba93ebf745f80f81dfd,
051d3da8d247bca7d1629b08254116609778423a): ingen endring i XPath eller testkatalog.

Arkivdelens `arkivperiodeStartDato`, `arkivperiodeSluttDato`,
`opprettetDato`, `avsluttetDato` og `arkivdelstatus` er separate
felt (Noark 5 XSD 3.1, 4.0 og 5.0, kilderepo
IKAMR/digital-archive-workflow, 8d28e312e1e38af8cb93bfe05cecef11e09af34f).
Visning fra lagret rapport, ikke ny normativ regel. Observerte år
stammer fra egne serier; valgte faglige år vises fra eksakt verifisert
perioderegister, uten arv. Mottakerrapport viser vurderte år bare for
valgt, verifisert fagpost. Manglende dato erstattes ikke av en annen.
