# Masterplan – status etter v0.3.1-a21-r02

## a33: indeksstatus og Innsyn (QA-12, implementert i delta)

a32 committet/pushet 60303fd; full Windows-test 6 388 kjørt,
6 265 bestått, 123 hoppet over, 0 feil. Praktisk klientobservasjon
av automatisk tung verifisering ved passiv statusåpning og utydelig
indeksstatus fører til a33 før release. Rett først historisk status,
eksplisitt full verifisering, behovsstyrt fulltekstgrunnlag og
avbrudd; deretter grafisk status, dokumentdekning og detaljvisning.
Se [endringsforslag](../../plans/DWM-ENDRINGSFORSLAG-INDEKSSTATUS-A270-A280.md)
og [målbilde 24](prinsippskisser/24-indeksstatus-og-klargjoring-mal.png).
Funksjonell QA-12 er releaseport, ikke krav om utført valgfri
A270/A280. QA-07 og tidligere praktiske/faglige akseptanser består.
a33-delta implementerer passiv historikk, eksplisitt verifisering,
behovsstyrt A280, statuspaneler og feilfilter. Native akseptanse av
målbilde, ytelse og tverrklient/Work-binding gjenstår. Ingen
releasebeslutning; full test.bat og QA-07 kreves.

## a32: gruppeavklaring (QA-06)

a31 committet/pushet d1db544; Windows-test 6 381 kjørt,
6 258 bestått, 123 hoppet over, 0 feil. a32 utvider eksisterende
gruppeavklaring til bekreftede puljer på inntil 100 nye funn
uten å endre beslutningssemantikk. Individuell A13-historikk,
omfang og kilde beholdes, og A32/A33/rapporter gjenbrukes.
Delresultat og avbrudd er eksplisitt; ny pulje må bekreftes.
Native Windows, stort Work og praktisk ende-til-ende-akseptanse
gjenstår. Gruppeaksept/ny beslutningskontrakt krever eieravklaring
før eventuell innføring; releaseavgrensning er ikke godkjent her.
QA-12 (a33) neste; QA-07 etter indeksretting.

## a31: journal- og periodeavstemming (QA-05)

a30 committet/pushet 29a304d; full Windows-test 6 372 kjørt,
6 249 bestått, 123 hoppet over, 0 feil. a31 viser rapportbundet
journalgrunnlag per kilde, Arkades egne status/meldinger, og
ekstra datofelt i periodematrisen. Ulike populasjoner og
års-/dagnivå holdes adskilt. Syntetiske regresjoner; faktisk
lesefeil og native Windows akseptanse gjenstår. Neste QA-06:
avklar eiergodkjent kontrakt før ny gruppebeslutningssemantikk.

## a30: årsdiagram (QA-02)

a29 committet/pushet 7a08b19; full Windows-test 6 365 kjørt,
0 feil. a30 gjenbruker felles YearBarChart med fast tegnforklaring
og Y-akse i Analyse, Resultatvisninger og faglig gjennomgang.
Horisontal rulling gjelder bare år og søyler. Separate årsserier,
talltabeller, periodematrise, kildegrunnlag og rapporter er uendret.
Native Windows, DPI/tema og praktisk akseptanse gjenstår. QA-05 neste.

## a29: vinduspolicy og tabeller (QA-01)

a28 committet/pushet 6a83b4e; full Windows-test 6 358 kjørt,
0 feil. a29 gjenbruker eksisterende vindus- og tabellmekanismer
for eierforankret normal åpning i trinn 5–7, skjermtilpasset
retur og brukertilpassede tabeller. Faglige arbeidsveier,
vurderingsgrunnlag og rapporter er uendret. Native Windows,
skjermbytte, DPI og praktisk akseptanse gjenstår. QA-02 neste.

## a28: avviksorientert arbeidsvei (QA-10)

a27 committet/pushet 5eb4a56; full Windows-test 6 351 kjørt,
0 feil. a28 kobler eksplisitt omfang i trinn 5 til avviksveien,
rapportbundne hovedtall, perioder, eksisterende referanse-/PUID-
spesialister, uavklarte arkivdelkoblinger og trinn 7. Sjekkliste/METS
gjenbrukes fra trinn 6–7 uten å erstatte Noark 5-validering.
Strukturvei, ekspertinnsyn, rapport- og godkjenningskrav er beholdt.
Native arbeidsflytakseptanse gjenstår. QA-01 neste, etter behov
prioritere reelle hindringer for faglig vurdering/rapport.

## a27: dokumentregister og referanseavstemming (QA-04)

a26 committet/pushet 95a22cc; full Windows-test 6 347 kjørt, 0 feil.
A27 gjenbruker eksisterende A265/A29, separat A210-inventar og
Arkade-kontroller i nivå 0/8/9, med direkte kategorifilter i eksisterende
referansedialog. Syntetisk 10 000-test viser like totaler og samtidig
10 000 absolutte referanser, også med Source frakoblet etter bygging.
Historisk planstatus er ikke faktisk registerstatus. Native Windows,
reelt eldre/stort Work, historisk kvitteringsavstemming og PUID-akseptanse
gjenstår; QA-10 neste etter aktiv roadmap. QA-08/09 består som
praktiske akseptansekrav. Ingen ny validator eller godkjenningsregel.

## a26: komplett KS (QA-03)

a25 committet/pushet 9dd9768; 6 340 Windows-tester, 0 feil.
a26 bruker eksisterende A8/A12 for fullstendig KS fra depotbundet
kanonisk Arkade-import. Historikk, kildeidentitet, fullstendige A13-
funnregistre og A32/A33 bevares. Syntetisk testet; native Windows,
store reelle nye/eldre Work og praktisk vurdering/rapport gjenstår.
QA-04 neste; QA-08/09 er fremdeles praktiske akseptansekrav.

## a24–a25: vurderingsintegrasjon og rapport

a24 er committet/pushet; fulltest 6 324 kjørt, 0 feil.
a25 leverer QA-09s integrerte, revisjonsbundne depotrapport via
eksisterende A32/A23 med standard depotutvalg, egne vedlegg A–D,
faglige begrunnelser og separate tekniske/faglige statuser.
Sjekklistestatus er ikke en godkjenningsgrad. Eldre
jobblisterapport forblir teknisk/periodisk. Native akseptanse av
alle vurderingsfamilier, eldre Work, samt store KS/A29-grunnlag
gjenstår. Aktiv prioritering er fortsatt roadmap.

## Tillegg etter samlet depotgjennomgang – 16. desember 2026

Masterplanens 11 punkter og A–D, målbildene 13–17 og 18–23 beholdes.
QA-01–07 fra dokumentasjonscommit 705ce594 beholdes; rekkefølgen
revideres i [roadmap](../../TODO-ROADMAP.md). QA-08–10 konkretiserer
spesielt punkt 5, 8, 9, 10 og 11: vurderinger og rapportering skal
henge sammen i praktisk arbeid; vurdering er ikke én universell status.
Ekspertens frie navigasjon i Avansert bevares, Enkel er veiledning.
Begge bruker samme autoritative registreringer, kildeomfang og
rapporter. Det skal ikke kreves systematisk gjennomgang av hvert
strukturnivå i avviksveien hvis beslutningsgrunnlaget kan dokumenteres
via overordnet arkiv-/arkivdel-/periodegjennomgang og avvik.

Workshop 18./21. desember er et praktisk delmål, ikke release eller
automatisk godkjenning. P0: QA-08/09; kritiske avhengigheter QA-03/04
løses først hvis de sperrer arbeidet. Test både modusbytte, registrering,
gjenåpning, faktisk HTML/vedlegg og eksplisitt beslutning. Videre
releaseport krever QA-03/04/08/09, øvrige avtalte kriterier, native
Windows og full test.bat. Ufullstendig generell sjekkliste alene
blokkerer ikke beslutning; faktisk nødvendig grunnlag kan ikke
utelates. Se [backlog](../../plans/DWM-BACKLOG-CONSOLIDATED.md).
Ingen ny implementasjon eller praktisk akseptanse i denne planen.

## Oppdatering etter praktisk a22/a23-gjennomgang (16. desember 2026)

A23 verifisert på dev-0.3.1-alpha, commit
c4919ef8eb084d3f925ef41c10e7faddd619617a. Praktiske observasjoner og
kollegas kodeanalyse har identifisert gjenstående forhold.
Tidligere forventning om umiddelbar release etter a21/a22/a23
erstattes av aktiv [roadmap](../../TODO-ROADMAP.md).

- QA-01/02: felles vinduspolicy, justerbare kolonner og fast
  tegnforklaring/Y-akse.
- QA-03: eldre 300-funnsgrense blokkerer komplett interaktiv KS.
- QA-04: A265/A29 status og referanseavstemming i nivå 0/8/9,
  uavhengig av KS.
- QA-05: kildevis journal-/periodeavstemming og lesediagnostikk.
- QA-06: vurdering av mange gjentatte avvik, avklar kontrakt.
- QA-07: native Windows og full test.bat på siste alpha og release.
  QA-03/04 releaseblokkerende; øvrige åpne punkter må være
  akseptert eller uttrykkelig avgrenset av eier.

Dette viderefører MP-06/08/12/13 og eksisterende krav, ikke ny
masterplan. Delvis implementerte funksjoner beholdes. Se
[backlog](../../plans/DWM-BACKLOG-CONSOLIDATED.md) og
[GUI-ToDo](../../plans/GUI-TODO.md) for kriterier.
Ingen ny kode eller nye testutfall.

## Oppdatering v0.3.1-a23 (16. desember 2026)

Utvidelse av praktisk sluttakseptanse etter pushet a22 (bd7843d64d):
PUID skal verifisere Work-register før klargjøring, ikke presentere
statistikk som MIN/MAX. Periodeinngang og eksisterende stolpediagram
sammen med eksplisitt avstemming av ytterår i trinn 5–7.
Enkeltfilfunksjoner, avbrudd, gjenåpning, scope og faglige perioderegistreringer
skal verifiseres i Windows før release. Ingen ny masterplan eller
endring av godkjenningsregler.

15. desember 2026. Vurdert mot masterplanens 11 punkter, målbilder 13–17,
supplerende prinsippskisser 18–23, tilgjengelig a21-r02-kode og praktisk
skjermgjennomgang. GitHub-grenen dev-0.3.1-alpha hadde ved kontroll
fortsatt a20-r02-versjon av roadmap, backlog, GUI-TODO og målbildedokumentet;
denne vurderingen gjelder den senere lokalt leverte kandidaten. Bruker
rapporterer at siste endringer så langt virker. Full Windows-akseptanse
er ikke dokumentert som bestått.

## Oppdatering v0.3.1-a22 (16. desember 2026)

MP-13 er implementert i delta mot pushet a21 (3ccf9f932e). Eksplisitt
helhetsvalg og uavklart omfang, ni temaer i trinn 7, restpunkter,
lagret konklusjon og bruk av eksisterende KS-/rapport-/depoteditorer.
Avvik uten sikker arkivdel åpnes i eksakt A33-populasjon; individuelt
funn verifiseres og lagres eksisterende ledger. Ingen omfangsfallback.
Dette løfter punkt 9 funksjonelt; visuell og praktisk akseptanse mot
målbildet 17 er fortsatt åpen. Øvrige åpnede MP-08-punkter består.
Neste er praktisk akseptanse; a23 ved blokkerende feil, deretter release.
Den historiske a21-r02-vurderingen følger nedenfor uendret.

## Status mot alle 11 punkter

| Punkt | Status | Vurdering og gjenstående |
| --- | --- | --- |
| 1. Gjenbruk av styrker | I hovedsak levert | Aktiv Analyse, PUID, objektleser, kontrollgrunnlag og registre er videreført. Praktisk verifiser spesialistfunksjoner. |
| 2. A–D: struktur, analyse, oversikt, veiledning | Funksjonelt levert, visuell delvis | Fri Analyse og to arbeidsveier; standardflaten viser fortsatt ofte en generisk tabell. |
| 3. Syv trinn | Levert, observert | 1–7, separat teknisk og faglig status. Trinn 7 egen dialog. |
| 4. Uttrekksoversikt | Nær målbildet, observert | Hovedtall, arkivdelstabell, dobbeltklikk, Neste/Fortsett og Analyse. Kontroller retur og gjenopptak. |
| 5. Struktur- og avviksvei | Levert, delvis visuelt | Fast nivåmeny, tilpassede målerader, direkte vurderinger, objektutforsker, funngrupper og prioritering. Mer faglige nøkkeltall og mer fremtredende avviks-/statusoversikt gjenstår. Full praktisk verifikasjon av begge veier. |
| 6. Analyse | Gjenbrukt og integrert | Tematisk arbeidsbenk og spesialistvisninger; PUID praktisk observert. Diagrammer, omfang og merknadsflyt må prøves på Windows. |
| 7. Tre detaljnivåer | Delvis visuelt | Helhetsoversikt, komplette målerader og kilde-/kontrollvisninger finnes. Standard bør være mer faglig og mindre råtabellpreget. |
| 8. Status og fremdrift | Funksjonelt i hovedsak levert | Nivå/rad/objekt og direkte KS har særskilte tellere, status og historikk. Farge i relevante celler og fremdriftslinje i funnfanen. Kontroller konsekvent fargebruk i alle profiler; ikke bland status og navigasjonsknappfarger. Ingen automatisk godkjenning. |
| 9. Samlet faglig vurdering | Funksjonelt langt på vei; visuelt delvis | A33-scope, restpunktstabell, registreringer, A19-depotvurdering og A32/A23-rapportprosess. Ikke full tematisk oppsummering som målbilde 17. Uavklarbare funn bør kunne åpnes direkte for oppfølging. |
| 10. Videreført funksjonalitet | I hovedsak levert | Se kodekart og MP-01–12; ikke en ny faglig database eller teknisk kontrollmotor. |
| 11. Roadmap og release | Sluttkandidat | a12–a21-r02 levert som inkrementer; MP-08, konkret rapport- og beslutningsflyt og full Windows-test gjenstår. |

Status angir implementasjon og observert GUI, ikke prosent av kravdekning,
prosjektets godkjenning eller bestått ende-til-ende-akseptanse.

## Trinn 7 – vurdering og foreslått sluttføring

Målbildet 17 er en konklusjonsflate med tematisk oversikt, restpunkter og
eksplisitt rapport/konklusjon. Dagens CombinedReview er først og fremst
en tabellarisk status- og oppfølgingsflate, med detaljer og eksisterende
spesialistinnganger. Godt fundament, men ikke helt målbildet.

- Et valgt omfang uten sikker arkivdel viser funn, men alle tre handlinger
  kan være deaktivert. CombinedReview._scope_changed og checked_part
  bruker scope_part; unassigned returnerer None. Det er riktig å
  sperre beslutning/rapport for dette omfanget, men ikke en god arbeidsflyt
  å sperre også oppfølging av identifiserbare funn.
- Hele uttrekket skal være en tydelig, eksplisitt inngang; behold arkivdel
  og gruppen uten sikker tilordning separat. Ikke gjenvelg et annet omfang
  ved filtrering; ikke gjett arkivdel. Unngå at sortering av tabell skjuler
  hele-uttrekket-oppsummeringen.
- Egen lesende oppfølging av uten-arkivdel/uttrekksfunn, med eksakt
  gruppe/ledger-identitet og revisjon; åpne eksisterende KS-arbeidsflate
  med korrekt filter. Direkte vurdering av et funn er bare tillatt når
  funnet selv er entydig og kildebundet. Behold sperrer for uavklarte
  identiteter og formell depotbeslutning; ingen automatisk overgang til
  hele uttrekket.
- Vis hovedstatus samlet: teknisk kontroll, KS vurdert/ikke vurdert,
  avklaringer/oppfølging, strukturvurderinger, sjekkliste/kravgrunnlag
  og formell beslutning. Skill manglende registrering fra null faktiske
  avvik og tell registrerte mål separat fra gjennomgangsdekning.
- Vis de ni temaene fra masterplanens punkt 9 og målbildet 17:
  Leveranse og dokumentasjon; arkivstruktur og innhold; perioder og
  sammenheng; dokumenter og filformater; bevaring og skjerming;
  kvalitetssikring og avvik; uavklarte forhold; samlet faglig konklusjon;
  rapporter og beslutningsgrunnlag. Gjenbruk A33-projeksjon
  og spesialistvisninger. Restpunkter kan være første standardvalg.
  Behold arkivdeltabell og full status som detaljvisning.
- Vis lagret konklusjon og status, med beslutning og rapport som
  eksplisitte handlinger. Ikke introduser nytt register eller tillat
  beslutning basert på ufullstendig identitet. Rapport gjelder fortsatt
  hele uttrekket og eksisterende valgs-/forhåndsvisning-/eksportprosess.
- Ved faktisk bruk: åpne og behandle et KS-funn, nivå-, målerad- og
  objektvurdering i test-Work; gå til trinn 7 og se samme status,
  merknad og historikk; åpne restpunkt og returner; velg poster til
  rapport, forhåndsvis og eksporter, sammenlign innhold og binding.
  Prøv andre arkivdeler, manglende grunnlag, endret revisjon og
  uavklarte funn. Full test.bat på kandidat og release.

## Prioritert forslag til beslutning

1. **a22 (foreslått, ikke implementert):** Trinn 7 – tydelig helhetsomfang,
   åpne uavklarte funn uten omfangsgjetting, tematisk konklusjonsoversikt
   og korrekt rapport-/beslutningsinngang.
2. **Praktisk akseptanse:** Gjennomfør hele vurderings-/rapportkjeden i
   test-Work, begge veier, gjenopptak, PUID, omfang/retur, native GUI
   og full test.bat.
3. **v0.3.1 release:** Etter bestått nødvendig akseptanse. Videre visuelt
   løft av nivåoversikter og avvikskort kan tas etterpå dersom
   prosjekteier godtar avvik fra opprinnelig visuelt målbilde. Ikke
   merk dem som ferdige ved å skjule gjenstående punkter.

## Supplerende prinsippskisser

Disse kompletterer, men erstatter ikke, syntetiske målbilder 13–17.
Fem opprinnelige prinsippskisser er kopiert uendret; avviksbildet er
nytegnet med samme illustrative innhold uten faktisk uttrekks-ID.
Historiske «planlagt»-markeringer i bildene er designhistorikk, ikke
dagens status. Prinsippskisser er ikke krav om identisk pixel-layout.

- [18 – Arbeidsflyt trinn 5–7](prinsippskisser/18-arbeidsflyt-trinn-5-7.webp)
- [19 – Fremdrift og rekkefølge](prinsippskisser/19-fremdrift-og-rekkefolge.webp)
- [20 – Faglige statusfarger](prinsippskisser/20-faglige-statusfarger.webp)
- [21 – Kvalitet og avvik (syntetisk)](prinsippskisser/21-kvalitet-og-avvik-syntetisk.png)
- [22 – To arbeidsveier](prinsippskisser/22-to-arbeidsveier.webp)
- [23 – Syv trinn](prinsippskisser/23-syv-trinn.webp)

Den faktiske skjermdumpen fra trinn 7 og Word-masterplanen med konkrete
arkivopplysninger skal ligge i autorisert arbeidsdokumentasjon utenfor
repoet, jf. AGENTS.md. Ingen runtimefiler endres med dette dokumentasjonsdeltaet.
