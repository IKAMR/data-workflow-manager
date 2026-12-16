# Noark 5 – produksjonslinje og arkivfaglig arbeidsbenk

## Presisering av målbildet – to moduser, samme faglige grunnlag (2026-12-16)

A–D er komplementære prinsipper, ikke fire separate vurderingsprosesser.
Enkel modus veileder via trinn 1–7, strukturvei og avviksvei.
Avansert modus gir ekspert fri tilgang til alle eksisterende resultater,
Analyse, spesialistvisninger, editorer, output JSON/HTML, evidens og
logger. Modusbytte skal bevare jobb, relevant omfang og registreringer;
ikke tving ekspert inn i samme sekvens. Ingen etablert ekspertfunksjon
fjernes ved forenkling av Enkel.

Avviksveien rendyrkes som arkiv/arkivdeler (nøkkeltall og års-/periodeprofil)
→ avvik og vurderingspunkter per del/heluttrekk (inkl. uavklart omfang)
→ dokumenter/formater ved behov → uavklarte forhold og trinn 7.
Strukturveien 0–9 og fri tematisk Analyse beholdes; direkte evidens og
retur til samme omfang fra begge veier. Trinn 7 samler, viser og åpner
eksisterende registreringer, ikke et ekstra kravsett. 
Faglig status skal reflektere registrerte vurderinger med identitet,
omfang og revisjon, uansett inngang. Rapportene er projeksjoner av
samme grunnlag, ikke en selvstendig faglig arbeidsprosess.
Se QA-08–10 i [backlog](../../plans/DWM-BACKLOG-CONSOLIDATED.md).

**Målbilde vedtatt som utviklingsretning 2026-12-15; ikke ferdig implementasjon.**
Utgangspunkt: v0.3.1-a11, commit `44690e545cde8758e929631986b53965b329d75b`.
Masterplanens 11 punkter ligger til grunn. Roadmap i [TODO-ROADMAP](../../TODO-ROADMAP.md)
styrer inkrementene; [backlog](../../plans/DWM-BACKLOG-CONSOLIDATED.md) styrer oppgaver.
Illustrasjonene er **syntetiske målbilder**, ikke skjermdump av fungerende kode.
Visuelt uttrykk følger aktivt Setup-tema; ingen obligatorisk grønn fargeprofil.

Se [status mot masterplan og supplerende prinsippskisser](MASTERPLAN-STATUS-OG-SLUTTAKSEPTANSE.md) for vurdering etter a21-r02 og implementert a22-sluttføring.

## 1. Hva videreføres

| Utgangspunkt | Styrker vi beholder |
| --- | --- |
| v0.2.8 | Tematisk Analyse, tabeller, årsdiagram, M-felt, detaljer til høyre, MIN/MAX PUID, Ofte sjekket, DAKM, kommentarer og sammenligning. |
| v0.3.0 | Fast Noark-nivåmeny, Faglig validering, måleverdier, helhetsoversikt, årsfordeling, metadata, vurderinger, evidens, tabell-/skriftjustering. |
| v0.3.1 | Produksjonslinje, uttrekksoversikt, struktur- og avviksvei, eksisterende KS-grupper, A29/A210, eksplisitt Fortsett, arbeidere, kilde- og revisjonsbinding. |

Ingen funksjon fjernes bare fordi den får ny inngang. Sjekk aktiv installasjonskjede,
funksjoner og tester før ny kode. Ingen parallell vurderingsdatabase.

## 2. Paradokset A–D

- A: Systematisk struktur Arkiv–Dokumentfil har én entydig rekkefølge.
- B: Tematisk Analyse krysser struktur, arkivdel og år fritt.
- C: Alt tilgjengelig ved behov.
- D: Standardvisningen porsjonerer relevant informasjon. Brukeren kan utvide
  til komplett detaljanalyse og kildeevidens uten å miste kontekst.

## 3. Produksjonslinjen

```mermaid
flowchart TD
  A["1 Velg uttrekk"] --> B["2 Arbeidsmappe"] --> C["3 Kontroller / kjør"] --> D["4 Teknisk oversikt"]
  D --> E["5 Uttrekksoversikt"]
  E --> F["6 Faglig gjennomgang"]
  F --> S["Strukturveien"]
  F --> X["Avviksveien"]
  S <--> T["Analyse – fri arbeidsbenk"]
  X <--> T
  S --> K["Felles vurderingsgrunnlag i Work"]
  T --> K
  X --> K
  K --> G["7 Samlet faglig vurdering"]
```

Trinn 1–4 beholder eksisterende teknisk kjede. Trinn 5 beskriver uttrekket,
trinn 6 brukes til arbeid, trinn 7 samler konklusjoner. Teknisk fullført er
ikke faglig godkjent. Trinn 7 er planlagt, ikke en ny kontrollmotor.

## 4. Trinn 5 – Uttrekksoversikt

![Trinn 5 syntetisk målbilde](13-uttrekksoversikt-mal.png)

Kort for dokumentstørrelse/inventar, fysisk filantall, arkivdeler og deklarert
periode. Venstre tabell alle ni nivåer med antall. Høyre arkivdelstabell
med medium, deklarert periode, registreringer og dokumentobjekter. Detalj
viser valgt arkivdels identitet, status og observerte år der dokumentert.
Ingen kryssføring av hele uttrekkets inventartall til arkivdel.

**Aktivering:** Enkeltklikk markerer; dobbeltklikk på nivå 1–8 åpner
Faglig gjennomgang på det nivået for hele uttrekket. Dobbeltklikk Dokumentfiler
åpner eksisterende PUID/formatarbeidsflate; dobbeltklikk en entydig arkivdel
åpner Arkivdel i valgt omfang. Returner til trinn 5, uten ny kontroll.
Handling skal bruke stabil raddata, ikke sortert radnummer. Ikke hent omfang
fra en tilfeldig markering i nabotabellen. Manglende/endrede data gir
synlig forklaring. Enter som likeverdig aktivering kartlegges i a13.
Fra a18 starter Neste og direkte trinn 6 på 0. Oversikt. Fortsett er eksplisitt og viser
sist lagrede gyldige posisjon for jobb/revisjon når tilgjengelig.
Analyse, dokumenter/formater, kvalitet/avvik og rapportinnganger skal være synlige.

## 5. Trinn 6 – to arbeidsveier

![Strukturveien syntetisk målbilde](14-strukturvei-mal.png)

Fast nivåmeny; de ni nivåene pluss 0 Oversikt. Standard er tilpasset
Helhetsoversikt; situasjonen avgjør hvilke opplysninger er mest nyttige.
Ingen generisk råtabell som standard for alle nivåer. Behold komplette
måleverdier, kontroller, funn, årsfordeling, metadata, vurderinger, objektutforsker
og kildedetaljer som relevante faner/handlinger. Detalj/evidens høyre.
Nivåmeny, Forrige/Neste og omfang har samme tilstand; hele uttrekket eller
entydig arkivdel. Ingen automatisk hopping over nivå med null funn.

| Nivå | Helhetsoversikt (minimum) | Eksisterende detaljinngang |
| --- | --- | --- |
| 0 Oversikt | Hovedtall, kjøre-/kontrollgrunnlag, dekning, fremdrift | Alle måleverdier / KS / Analyse |
| 1 Arkiv | Arkividentitet, status, arkivskapere | Objektleser, metadata, krav/ dekning |
| 2 Arkivdel | Identitet, medium, status, deklarert/observert periode, innhold | Arkivdelsliste, objektleser |
| 3 Klassifikasjonssystem | Antall, typer og sammenheng med arkivdel | Objektleser |
| 4 Klasse | Hierarki, tomme klasser, mapper/registreringer | Objektleser, fordelinger |
| 5 Mappe | Saks-/møtemapper, status, perioder, tomme mapper, relasjoner | Objektleser, perioder |
| 6 Registrering | Journalpost og øvrige typer, status, journalår, parter | Objektleser, journal/statusanalyse |
| 7 Dokumentbeskrivelse | Dokumenttype/status, hoveddokument/vedlegg, uten objekt | Objektleser og metadata |
| 8 Dokumentobjekt | Varianter, versjoner, konvertering, filreferanser | A29 Dokumentreferanser og objektleser |
| 9 Dokumentfil | Fysiske filer, PUID, filformat, valgt profil, avstemming | Eksisterende PUID MIN/MAX |

Ikke påstå tilgjengelighet for felter uten lagret, omfangsbundet grunnlag.

![Avviksveien syntetisk målbilde](15-avviksvei-mal.png)

Avviksvei: kildekoder (feil/advarsel/observasjon) adskilt fra menneskelig
vurderingsstatus, gruppeantall vs. forekomster. Prioriter alvorligste først,
Noark-rekkefølge, arkivdel for arkivdel eller egen prioritert rekkefølge
(ny støtte etter kartlegging). Filter: alle / ikke ferdig vurderte / krever
avklaring / ferdig. Forrige/neste funngruppe; valgfritt automatisk videre
**etter bekreftet lagring**. Avgrenset grupperedigering må vise antall, identitet
og konsekvens før lagring. Ingen automatisk aksept av uentydige funn.

### a14 – implementering og akseptanse (MP-04/05)

- Funngrupper er kilde-/testspesifikke. Vis treff i filter / alle funn i
  valgt område, arkivdel og kildestatus; egne antall ferdig, avklaring
  og ikke vurdert. Ikke summer overlappende Noark-nivåer.
- Alvorligste, hovedområde, arkivdel, kilde og original rekkefølge
  beholdes; egen prioritet lagres som lokale gruppe-ID-er for verifisert
  rapport/KS-indeks (maks 100, sist prioritert først). Ingen faglig status.
- Individuell vurdering og valgfri automatisk videre etter bekreftet
  lagring. Ved slutten av gruppen går bruker til gruppelisten.
- Gruppeavklaring: velg én arkivdel, filter Ikke vurdert, én gruppe
  med 1–20 direkte arkivdelbundne funn. Forhåndsvis alle identiteter,
  begrunnelse og rapportvalg; bekreft status Krever avklaring.
  Gjenbruk eksisterende append-only KS-lagring for hvert funn, kontroller
  revisjon og gruppemedlemskap igjen. Ikke atomisk; ved delvis feil
  vis antall bekreftet, ikke automatisk gjenta. Samtidige separate
  klienter er ikke transaksjonelt låst; operer med én skrivende klient.
  Aksept/ikke relevant/kontekst dokumentert vurderes enkeltvis.
- Fremdrift teller ferdige funnposter, ikke kravdekning. Avklaringer
  er ikke ferdige. Null funn eller manglende KS-grunnlag gir ikke 100 %.
  Kildekoder og eksisterende faglige statuskoder endres ikke.
- Fortsett viser sist lagret rapportbundet kandidat (lokal QSettings).
  Eksakt KS-indeks verifiseres ved åpning; uten gyldig bokmerke starter
  Arkiv. Ny start via Neste ignorerer gammel posisjon.
- Analyse viser direkte inngang til samme KS-ledger, ikke en blanding
  av tematisk delresultatmerknad og KS-vurdering. Retur fra Analyse
  leser oppdatert vurderingsgrunnlag med samme nivå/omfang.
- Akseptanse: målbilde 15, status og kildegrad i begge veier, gruppe og
  individuelle poster, sidegrenser, bytt arkivdel og jobb, stengt Work,
  utdatert bokmerke, avbrudd og delvis lagring, retur fra Analyse,
  100 % vurdert uten påstand om kravdekning. Native Windows gjenstår.

### a15 – periode, journal og sammenheng (MP-06)

- To lesende faner inne i Innhold og metadata. Nivåmenyen og de eksisterende
  måleverdi-/funnfanene beholdes. Kontekstfaner gjelder valgt omfang på tvers av nivå.
- Periode og år: oppgitt leveransemetadata (ikke SHA-bundet til rapport),
  arkivuttrekk.xml eller valgt arkivdels arkivperiode og opprettet/avsluttet
  separat. Vis fem dateringsgrunnlag, samt løpende/offentlig journal og
  endringslogg for hele uttrekket. Radvalg viser årsfordeling, opphav og
  rapport-SHA. Observerte år utenfor oppgitte ytterår er deskriptiv
  informasjon; endringslogg er ikke arkivperiode.
- Journaler og sammenheng: projiser samme A46-målerader, ikke nye
  tester. Grunnlag som mangler eller ikke gjelder omfanget vises eksplisitt.
  Samme rader på flere nivåer vises én gang. En journalavstemming vises
  bare når alle tre serier er dokumentert og et sammenligningsfunn finnes.
- Tematisk Analyse åpnes på Perioder og år eller Bevaring og skjerming
  med samme arkivdel. Eksisterende kontrollmatrise på alle nivåer
  er tilgjengelig; ikke implisitt normativ dekning. Ingen endring i Work.
- Native akseptanse: heluttrekk og én arkivdel, ulike ytterår, tom/
  manglende årsserie, journalfiler som ikke er arkivdelbundet, retur fra
  Analyse, visning av kilde og SHA, bytte nivå/scope, ingen ny kjøring.
  Fullstendig årstabell og diagram beholdes i Analyse; ikke duplisert.
  Importert KDRS-evidens og eksisterende periodevurdering forblir i
  sine etablerte spesialistvisninger, ikke blandet med DWM-rapporten.

## 6. Analyse – den frie arbeidsbenken

![Analyse syntetisk målbilde](16-analyse-mal.png)

Fast venstremeny:
Alle delresultater; Struktur; Perioder og år; Metadata og verdier;
Dokumenter og filformater; Bevaring og skjerming. Sentralt stor tematisk
tabell/diagram, til høyre delresultat/evidens/merknad/DAKM. Omfang, år, søk
og filter, Ofte sjekket, sammenlign uttrekk og individuelle analyser.
PUID MIN gir samlet tabell med viktige kolonner; MAX gir filterpanel,
resultater og detalj. Eksisterende kopivalg/-historikk, formatprofil,
supplerende klassifisering, KS og dokumentavstemming beholdes.
Fra trinn 5 og begge veier i trinn 6 skal Analyse kunne åpnes direkte og
returnere til opprinnelig valg, uten at det blir en obligatorisk tredje vei.

### a13 – implementering og akseptanse

- Fast nivåmeny følger den samme nivåvelgeren som Forrige/Neste fra 0 til 9.
  Ved a13 startet ny gjennomgang på Arkiv (erstattet i a18 av 0. Oversikt); eksplisitt Fortsett bruker lagret posisjon.
- Helhetsoversikt velger relevante eksisterende målerader for nivået,
  med uendret verdi, status og evidens. Måleverdier (alle) beholder full
  liste og temafilter. Objektleser, Dokumentreferanser og PUID åpnes
  med etablerte innganger. Målbildet er ikke en ekstra datamodell.
- Analyse åpnes direkte fra trinn 5 og begge veier i trinn 6 gjennom
  aktiv installert Analyse-klasse. I trinn 6 overføres entydig arkivdel,
  og rapportrevisjonen kontrolleres ved åpning. Analyse er en separat
  arbeidsbenk: hele-uttrekket-statistikk beholder sin eksisterende
  omfangsmerking. Lukk returnerer uten å endre nivå, tema eller funn.
  a14: les oppdatert KS-grunnlag etter retur; ingen ny kontroll.
- Enter i trinn 5 tilsvarer dobbeltklikk; enkeltklikk markerer. Andre
  radaktiveringer kartlegges videre, ikke en global snarvei.
- Akseptanse: nivå 0–9, begge veier og scoped Analyse, tilbake uten
  navigasjonshopp, MIN/MAX, DAKM, kommentarer, diagram, evidens, store
  uttrekk og ulike skjermstørrelser. Praktisk Qt/Windows gjenstår.

## 7. Tre detaljnivåer

| Visning | Bruk |
| --- | --- |
| Helhetsoversikt | Standard: relevante aggregater, forklaringer, oppfølging |
| Detaljert analyse | Alle måleverdier, fordelinger, filtre, diagram og objektleser |
| Kontrollgrunnlag/evidens | Individuelle testutfall, kilde, rapport-ID/hash, XML/JSON og kravreferanse |

Skrift/DPI, tabellbredde og splitter følger GUI-057; full verdi tilgjengelig,
ingen unødvendige repetisjoner; skjul ferdig fremdrift, vis pågående fase
og avbrudd. Ikke fastlåst skjermstørrelse eller farge.

## 8. Felles status og fremdrift

| Farge (supplerende tekst) | Brukerbetydning som må avstemmes mot eksisterende koder |
| --- | --- |
| Grå | Ikke vurdert |
| Blå | Gjennomgått og dokumentert |
| Gul | Krever avklaring |
| Grønn | Akseptabelt avvik |
| Rød | Ikke akseptabelt – krever oppfølging |
| Grå | Ikke relevant – begrunnet |

Fargene er designforslag, ikke nye persistente statuskoder. Behold eksisterende
A4/KS og Work-identitet. Faglige merknader er separate fra arkivets originale
merknader. Faglig fremdrift: telletype og nevner synlig, f.eks. 24 av 80
illustrative funn vurdert; skille avklaringer, avsluttede vurderinger og
strukturdekning. 100 % vurderte funn er ikke 100 % kontroll-/kravdekning.
Skille teknisk kontroll, vurdering, gjennomgangsdekning og formell beslutning.
Ved ukjent dekning: ukjent, ikke null.

## 9. Trinn 7 – Samlet faglig vurdering

![Samlet vurdering syntetisk målbilde](17-samlet-vurdering-mal.png)

Lesende oppsummering av leveranse, struktur og innhold, periode og
sammenheng, dokumenter/formater, bevaring/skjerming, KS, avklaringer,
konklusjon og rapport. Fra hvert restpunkt tilbake til riktig eksisterende
vurdering, med samme evidens. Rapporter gjennom etablert rapportmotor og
binding: forhåndsvis full pakke, eksport samme verifiserte bytes, ingen
automatisk godkjenning eller nytt vedtaksregister. Uavklart skal vises
og eventuelle beslutninger registreres av bemyndiget bruker.

### a16 – implementasjon og kontroll mot målbildet

- Trinn 7 er en egen dialog over trinn 5 eller 6; A33-tabellen velger
  hele uttrekket eller entydig arkivdel, med separat uavklart identitet.
  Restpunkter og hovedtall vises med direkte innganger til eksisterende
  arbeidsflater. Uavgrensbare rader får ikke aktiv beslutningshandling.
- Kildebundet rapportvalg og frosset forhåndsvisning bruker A32/A23.
  Rapport er på uttrekksnivå; velg hele uttrekket eksplisitt. Ingen ny
  KS-innstilling fra trinn 7; eksisterende KS-arbeidsflate eier den.
  Depoteditor A19 krever eksplisitt valg og bruker, eventuell fullmakt og
  journalreferanse. Native sammenligning med målbildet 17 gjenstår.
- Tillegg trinn 6: «Periode og antall», deklarerte og observerte rader
  ved siden av årsdiagram/tabell. Vis separate serier for mapper,
  registreringer, journalposter, dokumentbeskrivelser og dokumentobjekter
  (forelderdato); sum per måltall, ikke på tvers av typer. Manglende år
  vises med strek, eksplisitt null som 0. Journalfiler/endringslogg
  beholdes i separate kilde-rader. Diagram/Tabell/Diagram + tabell.
- Ingen ny normativ kontroll, automatisk konklusjon eller register.
  Direkte sjekklistepunkter og KS-funn har forskjellige nevnere.
  Restpunkter for kravdekning og detaljert periodevurdering beholder
  etablerte spesialistvisninger; videre målbildetilpasning i MP-08.

### a17 – stabiliseringskandidat mot målbildet

- Kompakt status i trinn 7: omfang, kildestatus, funn, uten direkte KS,
  avklaringer, sjekkliste og depotvurdering; full A33-tabell kan velges.
  Restpunkter prioriteres i tilgjengelig plass. Dobbeltklikk omfang åpner
  restpunktoversikten, dobbeltklikk restpunkt åpner riktig arbeidsflate.
- Filtrering/oppdatering beholder kun samme eksakte scope-ID. Hvis raden
  ikke er synlig eller identiteten ikke er verifisert, ingen beslutning
  eller rapporthandling; eksplisitt valg eller fjern filter. For beslutning
  revalideres samme omfang ved lagring. Feil/avbrudd viser ikke gammel status.
- Sperrede poster og sjekkliste får konkrete filtervalg; dokumentobjekt /
  dokumentreferanser og dokumentfil / PUID er separate nivåinnganger.
  Kildeverifisert A33-oppdatering erstatter felles Session-status, uten å
  skrive Work eller opprette nye kontroller. Lukking under innlasting
  ber om avbrudd og avventer ferdigsignal med synlig status, uten
  blokkerende venting i trinn 7; modal trinn 6/7 frigjøres etter retur.
- Årsdiagram viser valgte sumserier også uten tabell (ingen sammenblanding
  av datofelt), med kilde/SHA i verktøytips og null/ukjent i tabell.
- Målbildet 17 angir informasjonsprioritering, ikke krav om ny parallell
  dialog eller nøyaktig pikselreproduksjon. Native Windows-visuell test,
  praktisk gjennomgang og releaseport er fortsatt åpne; se
  [MP-08 akseptansematrise](../../plans/GUI-TODO.md#mp-08--akseptansematrise-før-v031).

### a18–a20 – etter praktisk skjermgjennomgang

a18: 0. Oversikt → 1–9 → 7. Samlet faglig vurdering. Helhetsoversikt
skal gi lesbare nøkkeltall og opplysninger for valgt nivå; full
måleverdiliste beholdes. Velg en rad for kilde/detalj og dobbeltklikk
aktivt nivå for spesialist; originalen for komplette lister.
Ved dobbeltklikk under nivåinnlasting avventes vellykket ferdigsignal.
KDRS C20: original XPath i IKAMR/KDRS_Query, commit
`a68d809ee04c8aceb75976c668bf9746e26d67cb`,
`doc/xml-queries_noark5_2026-05-26.txt` linje 1204.
Strømme-evaluatoren retter not(text()) uten å endre katalogens regel.
Eldre lagret resultat endres ikke; ny kjøring bare på eksplisitt bestilling.
PUID viser identifisert navn, versjon, antall og profil separat fra
faglig status. Ukjent er ikke null. To ulike referansetall kan ikke
likestilles. Analyse beholder tverrgående frie tema.

a19 (implementert i delta): direkte Vurder nivå og Vurder valgt målerad
i Helhetsoversikt/Måleverdier (alle), med egen statuskolonne, begrunnelse,
historikk og Lagre/neste. Samme statusvalg i eksisterende A8 objekt-/felteditor.
Nivåets fremdrift teller nivået og dets entydig kildebundne målerader
(ferdig, avklaring/oppfølging, ikke vurdert), ikke objekter, KS-poster
eller kravdekning. Gjennomgått nivå er ikke godkjent uttrekk.
Samme målerad i begge tabeller gir én vurdering; formatert verdi eller
radposisjon er ikke identitet. Arkivdel er eksakt separat omfang.
Rader uten entydig SHA-kilde er ikke vurderbare enkeltvis; bruk nivå
eller eksisterende spesialist. Tverrgående periode-/journalfaner er lesende.
KS-funn endres via eksisterende Funn og vurderinger, delt med avviksveien.
Akseptanse: målbildet 14/15, status/setning synlig ved valg, historikk,
kildeendring sperrer, Lagre/neste kun etter bekreftet lagring, ren retur.
Native akseptanse gjenstår.
a20 (implementert i delta): trinn 7 viser aktuelle strukturvurderinger
og åpne/sperrede restpunkter separat fra KS. Eksisterende A32/A23
rapportprosess bruker samme aktuelle vurderinger, kildegrunnlag og
eksplisitte mottakervalg; ingen automatisk godkjenning.
Visuell prioritering (a20-r02): identisk navigasjonsfarge for Forrige
og Neste i alle Qt-vinduer, også nivånavn, Fortsett og retur.
Skoggrønn profil bruker blått; øvrige profiler kontrasterer mot vanlige
knapper. Lagre og neste er en egen lagringshandling. Ordinære knapper
følger Setup-temaet. Rød reservert destruktive handlinger.
Deaktivert tilstand og fokus beholdes; profilbytte oppdaterer åpne vinduer.
a21 (implementert i delta): PUID og dokumentreferanser samt sentrale
spesialistinnganger/returknapper får samme navigasjonsfarge. Vis eksplisitt
tilbake til faktisk foregående arbeidsflate: trinn 7 → faglig gjennomgang
eller uttrekksoversikt; restpunkt → samlet vurdering. Ingen endring i
modal livssyklus, aktivering, lagring, omfang eller revisjonsvern.
Native akseptanse mot målbilder består. a22 implementerer MP-13 etter ny vurdering.

r02 presiserer: kontrastfarge for sekvens, hovedretur og PUID/MIN/MAX;
Utforsk objekter, Dokumentreferanser og Analyse er ordinære snarveier.
Objektutforsker skal nå valgt nivå 1–8 og kunne bytte type uavhengig
av om valgt objekt har barn. Avvik i faktisk indeks skal vises, ikke
skjules ved overgang til en annen type.

a22: Trinn 7 har ni temainnganger og standard Uavklarte forhold.
Heluttrekk og uten sikker arkivdel kan velges eksplisitt uavhengig av
tabellfilter. Uavklart omfang åpner låst eksisterende KS-arbeidsflate
med presis A33-populasjon, gruppe- og funnidentitet og rapport/indeksbinding;
ingen nytt register eller automatisk arkivdeltilordning. Registrert
konklusjon og formelle beslutningsopplysninger vises fra A33. Rapport
forblir en eksplisitt handling for hele uttrekket. Retur til samme
omfang/restpunkt og native akseptanse kontrolleres mot målbildet 17.

## 10. Omfang, gjenbruk og kontroll

Se [kodekart](../../CODE-MAP.md) for faktiske innganger. Ved hver endring:
test eksisterende funksjon, kontroller aktiv runtime og dokumenter hva som
er gjenbrukt. Syntetiske målbilder er visuell akseptanse, ikke testresultat.
Ikke legg faktiske uttrekk, filstier, skjermbilder eller logger i repo.
Målbildene er nytegnede fra skjermdumpenes informasjonsstruktur og
masterplanens illustrasjoner; alle navn og tall er fiktive.

## 11. Leveranse og releaseport

Følg revidert roadmap a12–a22 og MP-01–MP-13 i backlog. Et inkrement
leveres som én rot-relativ delta, dokumentasjon og commit-tekst. Bruker
kjører test.bat og praktisk akseptanse før commit. Ingen release når
blokkerende feil, manglende nødvendig test, feil scope eller datatap
gjenstår. Ikke omgå verifikasjon for å nå en dato.

**Konklusjon:** Strukturveien gir systematikk; Analyse gir forståelse;
Avviksveien gir målrettet oppfølging; trinn 7 gir konklusjonen.
Produksjonslinje og arbeidsbenk er komplementære.
