# DWM – faglig valideringsstrategi for Noark 5

**Revidert masterplan 2026-12-15:** Produksjonslinjens syv trinn og den frie
tematiske Analyse-arbeidsbenken er komplementære. Strukturvei og avviksvei
deler eksisterende Work-/KS-grunnlag; progressiv detaljering, nivåspesifikk
helhetsoversikt og direkte Analyse. Tidligere mål og kontrakter beholdes,
men ved motstrid om fremtidig GUI og rekkefølge gjelder [målbildet](../design-reference/noark5/PRODUKSJONSLINJE-OG-FAGLIG-GJENNOMGANG.md)
og [gjeldende roadmap](../TODO-ROADMAP.md). Ikke innfør ny fagdatabase.


**Presisering 2026-12-15:** Faglig gjennomgang skal bygge på verifisert,
allerede produsert evidens. Ny full kontroll skal planlegge nødvendig
avledet etterarbeid når relevante kilder foreligger; eldre Work skal kunne
klargjøres selektivt uten å gjenta verifiserte tester. Dette er et mål for
a10, ikke implementert ny standardkjede i a9. Se [teknisk plan](../workflow/ETTERKONTROLL-OG-EVIDENSAVHENGIGHETER.md)
og [gjeldende roadmap](../TODO-ROADMAP.md).

**Retning besluttet 2026-12-06.** Utgangspunkt: v0.2.7-a64, `dev-0.2.7-alpha`, commit `e538afcb5ab01fb44bef762d6c52a9b459413394`. Nytt utviklingsløp: v0.3.0 fra a1, etter v0.2.7. Dette er en målbeskrivelse og et grunnlag for å avgrense inkrementer, ikke en beskrivelse av funksjonalitet som er levert i v0.2.7. Detaljert utforming og omfang for hvert inkrement avklares før kodeendring.

**Presisering ved oppstart av v0.3.0 (2026-12-07):** Problemorientert førstegjennomgang, bevaring av eksisterende faglige vurderingsbegreper og metodisk Noark 5-opplæring/kildeinnsyn er del av målbildet. `main` og `dev-0.3.0-alpha` står ved gjennomgangen på releasecommit `3db7d263a0c26d94420a0e915fedfcd9d0c85ea4`. Ingen ny GUI-funksjonalitet, klassifiseringsregel eller normativ kontroll innføres av denne dokumentasjonsoppdateringen.

**Presisering etter v0.2.8 (2026-12-07):** `main` og `dev-0.3.0-alpha` er synkronisert på `cc482aa7f95c53034763e25d041bc46885fb2479`. Den blokkerende Qt-lukkefeilen (backlogpunkt 32) er rettet i v0.2.8; releaseansvarlig har rapportert bestått `test.bat` og vellykket praktisk gjentakelse av den opprinnelige feilsekvensen. Historiske feilbeskrivelser i tidligere releaser og backlog beholdes. Punkt 32 regnes som løst for den opprinnelige feilsekvensen; bred GUI-akseptanse er fortsatt en egen oppgave.

**Nivå 0 er balansert helhetsoversikt**, ikke et tiende Noark-objekt eller et ensidig avviksregister. Standardfilter er Alle. Vis både positive og negative resultater, hovedtall, samsvar og kontrollgrunnlag som mangler. Brukeren kan skifte til problemorientert gjennomgang uten å endre fakta eller faglig status. Skillet mellom teknisk vellykket kontroll, funn, registrert faglig vurdering og endelig depotbeslutning beholdes. Faglig alvorlighetsklassifisering og eventuell tidlig avvisning skal ikke utledes automatisk av `ERROR` eller av antall funn.

Første implementasjonsinkrement er avgrenset i [faglig valideringsarbeidsflate](../quality/NOARK5-VALIDERINGSARBEIDSFLATE.md). Det dokumentet beskriver faktisk levert funksjon, ikke hele v0.3.0-målbildet. Tidligere etapper nedenfor leses i lys av denne presiseringen.

## 1. Retningsvalg og avgrensning

DWM skal være elarkivarens verktøy fra mottatt elektronisk arkiv til systematisk innholdsvalidering, kvalitetssikring, avklaring, godkjenning og dokumentasjon for bevaring. Teknisk fullført kjøring er utgangspunktet for faglig arbeid, ikke bevis på faglig godkjenning.

Arbeidsprosessen skal styres av det faktiske arkivinnholdet og depotets dokumentasjonsbehov, ikke av hvilke kontrollmotorer, råfiler, historiske rapporter eller separate GUI-dialoger som finnes. Dagens tekniske fundament er omfattende; en vesentlig del av utviklingsbehovet er å sammenstille, gjøre tilgjengelig og vurdere eksisterende resultater. Samtidig må reelle hull i kontroll- og innholdsdekningen identifiseres og lukkes. Ny presentasjon er ikke i seg selv en ny validering.

- **Behold dagens Enkel modus for teknisk testing av ett og flere uttrekk.** Ikke ombygg jobbregistrering, kjøreplan, start/fortsettelse, arbeidsflyt eller eksisterende A270/A280-indeksering som del av GUI-omleggingen. Samme vern gjelder Avansert modus. Nødvendige, særskilt avtalte feilrettelser er ikke utelukket.
- Én tydelig inngang, foreslått navn «Faglig validering…», fra ferdig behandlet jobb. Eksisterende Analyse, Resultatvisninger, Kvalitetssikring og Kjøredetaljer beholdes med sin funksjonalitet; synlig plassering og behov for egne hovedinnganger vurderes senere. Ingen sletting eller utfasingsbeslutning nå.
- Ett stabilt, tab-basert hovedvindu med en enkel gjennomgangsrekkefølge. Ingen ny parallell valideringsmotor, vurderingsdatabase eller rapportmotor. Gjenbruk eksisterende tjenester og registre; kompletter der det er dokumenterte mangler.
- Sjekklisten er den overordnede faglige rammen. Den følger valideringen fra leveranse til godkjenning; se [depotets sjekkliste og leveransedokumentasjon](../quality/DEPOT-SJEKKLISTE-OG-LEVERANSEDOKUMENTASJON.md).
- De ni Noark 5-nivåene er ryggraden i innholdsvalideringen. Ta utgangspunkt i eksisterende individuelle analyser, historiske KDRS Standard/U1/U2, Noark-kataloger og faktiske arkivobjekter; ikke begrens dekningen til saksmapper og journalposter.
- Samme faglige arbeidsflate støtter både systematisk gjennomgang av alt relevant innhold og problemorientert gjennomgang med tidlig vurdering av om videre behandling er hensiktsmessig. Filtervalg er ikke nye normative regler eller lagrede faglige statuskoder (se punkt 7.1).
- Metodisk opplæring og versjonsspesifikt Noark 5-oppslag skal gjenbruke de samme ni nivåene, egenskapene og kildekoblingene som valideringen. Det skal være mulig å studere standarden uten en aktiv uttrekksjobb, og å gå begge veier mellom kildene og DWM (se punkt 5.2).
- Originalt arkivmateriale er skrivebeskyttet. Faglige forklaringer, vurdert periode, eventuelt korrigert arbeids-LABEL og rapportgrunnlag lagres separat, med proveniens. Ingen omskriving av opprinnelige XML-verdier, testresultater eller mottatt dokumentasjon.

Denne planen erstatter tidligere prioriterte gjennomføringsrekkefølger for faglig validering og den tidligere a65-kandidaten. [Konsolidert backlog](DWM-BACKLOG-CONSOLIDATED.md), [GUI-ToDo](GUI-TODO.md) og NAV-kravene beholdes som funksjons-, erfarings- og akseptanseregister. Tidligere uferdige oppgaver slettes eller markeres ikke som løst. [Faglig kontroll og rapportering](../quality/NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md) og [depotpresentasjon](../NOARK5-DEPOT-PRESENTATION-AND-ASSESSMENT.md) beskriver etablert faglig grunnlag, eksisterende arbeidsflater og eldre mål. Ved motstrid om fremtidig arbeidsrekkefølge og hovedflate gjelder denne strategien. Gjeldende kode-, kilde-, lagrings- og sikkerhetskontrakter består til en eksplisitt endring er avtalt og verifisert.

## 2. Ett hovedvindu – fast navigasjon og progressiv detaljering

Forslag til felles arbeidsflate for valgt jobb og rapportrevisjon, tilgjengelig fra både Enkel og Avansert modus. Vinduet skal kunne maksimeres, ha justerbare paneler og fungere på bærbar PC så vel som stor skjerm. Ingen plikt til flere skjermer.

```text
DWM – Faglig validering | valgt uttrekk / Noark-versjon / grunnlag
Omfang: Hele uttrekket eller valgt arkivdel | Sjekkliste… | fremdrift
Gjennomgang: Alle / Problemområder | Filtre… | Noark 5-oppslag / opplæring…

Leveranse | Innhold | Sammenheng | Periode | Godkjenning | Rapporter

Venstre ramme:           Hovedflate for valgt tema / egenskap
0 Oversikt               Balansert helhetsoversikt (standard: Alle)
1 Arkiv                  Oversikt | Metadata | Kontroller | Vurderinger
2 Arkivdel               Lesbare hovedtall, fordelinger, relevant evidens
3 Klassifikasjonssystem  Valgt rad / gruppe / forekomst og faglig kontekst
4 Klasse                 Relaterte sjekkpunkter og registrerte vurderinger
5 Mappe                  Detaljer / kontekst / dokument ved behov
6 Registrering
7 Dokumentbeskrivelse
8 Dokumentobjekt
9 Dokumentfil

Forrige | gjeldende nivå og gjennomgangspunkt | Neste
```

Skissen gjelder hovedfanen Innhold. Andre hovedfaner har tilsvarende temaliste i venstre ramme, ikke ni irrelevante objektnivåer. Endelig etikett, plassering av detaljpanel og fanebredde prøves i native Qt før større omlegging. Skissen er ikke en låst visuell spesifikasjon.

Prinsipper for brukeropplevelse:

- Jobbidentitet, faktisk Noark-versjon eller usikker versjon, valgt omfang og grunnlagsstatus er alltid tilgjengelige. Samme omfang beholdes ved navigasjon når det er relevant. Bytte til en annen jobb eller rapportrevisjon skal være eksplisitt; ingen sammenblanding av historikk.
- Forrige/Neste går metodisk gjennom relevante gjennomgangspunkter og deretter mellom nivåer/faser. Vis hvilket punkt som er valgt, gjenstående omfang og hvorfor noe eventuelt er utelatt. Direkte hopp til et nivå, egenskap eller uavklart forhold er alltid mulig. Ingen tvangslåst veiviser.
- Tilby felles, kombinerbare filtre for problemområder og faktisk faglig behandling; vis aktivt filter, omfang og utelatte punkter. En kompakt, tverrgående problemoversikt kan åpne riktig nivå, egenskap og evidens direkte. Forrige/Neste kan følge det synlige utvalget; normal gjennomgang og ufiltrert total er alltid tilgjengelige.
- Faglige hovedtall og lesbare verdier først; rå JSON, XPath, XML, kontrollmotor, hash og intern identitet under evidensdetaljer. Vis ikke samme informasjon som en rekke permanente dashboardkort.
- Vis relevante sjekkpunkter og faglige registreringer der de hører hjemme. En samlet sjekkliste er tilgjengelig fra alle faser. Vurdering kan registreres fra den aktuelle raden uten at brukeren først må åpne en annen arbeidsflate.
- Hovedvinduet beholder valgt rad, omfang, underfane, filter, scroll og faglig kontekst ved retur fra detaljvindu. Ulagrede endringer må håndteres trygt. Lagret gjennomgang kan fortsettes etter omstart.
- Detaljvinduer for hierarki, XML, dokumenter, full rapport og andre plasskrevende undersøkelser er ønskelige. De er en del av arbeidsprosessen, ikke nye obligatoriske hovedinnganger. Felles detaljåpning/lukking, Enter/dobbeltklikk, X/Escape, geometri og arbeidstråder må fungere robust.

## 3. Seks hovedfaser

| Fane | Faglig formål og forventet resultat |
| --- | --- |
| 1. Leveranse | Forstå mottatt arkivpakke, identitet/METS, arkivskaper, avtale, proveniens, produksjon, dokumentasjon og deklarert omfang. Registrer mangler og foreløpige spørsmål. Ingen tidlig tvang til å godkjenne perioden. |
| 2. Innhold | Metodisk gjennomgang av alle ni hovednivåer, hele uttrekket og per arkivdel. Observerte verdier, relevante kontroller, forekomster, kontekst og faglige vurderinger. |
| 3. Sammenheng | Samlet avstemming av journaler, endringslogg, referanser, integritet, skjerming, kassasjon, beskrivelse og krav-/kontrolldekning. Tverrgående forhold som ikke kan forstås isolert på ett nivå. |
| 4. Periode | Sammenhold deklarert periode, opprettelses-/avslutningsdatoer, faktisk aktivitet, arkivdelhistorikk og arkivskapers dokumentasjon. Vurder arkivdelene og hele uttrekket, med begrunnet oppdatering av arbeidsmetadata ved behov. |
| 5. Godkjenning | Samlet sjekkliste, dokumentert gjennomgang, faglige funn, spørsmål, restavvik, arkivskapers svar og eventuelle forbehold. Innstilling og eksplisitt depotbeslutning i korrekt omfang. |
| 6. Rapporter | Velg mottaker og faktisk rapportinnhold. Full forhåndsvisning, innholdsvedlegg, teknisk evidens, sjekkliste, periode, KS, godkjenningsgrunnlag og dokumentasjon til bevaringsløpet. |

Fasene er en anbefalt rekkefølge; vurderinger oppdateres underveis. Rapporter og sjekkliste skal kunne åpnes også før alle faser er gjennomgått, med tydelig utkaststatus og dokumenterte mangler. Arkivskapers svar kan medføre ny gjennomgang eller ny leveranse. Fasen Godkjenning er ikke en knapp som godkjenner alt.

## 4. Innhold – ni hovednivåer

Hvert nivå har samme grunnmønster. Tabellen er en faglig navigasjonskatalog, ikke et uttømmende metadataregister eller en normativ kardinalitetsbeskrivelse. Eksakte Noark-versjoner, typer, relasjoner og felttilhørighet verifiseres mot kildebiblioteket før nye regler eller dekning hevdes.

| Nivå | Hovedområder for gjennomgang |
| --- | --- |
| 0 Oversikt | Positive og negative kontrollresultater, hovedtall, avstemming, manglende grunnlag, faglige registreringer og prioriterte undersøkelser. Ikke et XML-objektnivå. |
| 1 Arkiv | Identitet, arkivskapere, tittel/beskrivelse, arkivstatus, dokumentmedium, datoer, system- og provenienskontekst, deklarert og observert innhold; referanse til `arkivuttrekk.xml`. |
| 2 Arkivdel | Identitet, status, dokumentmedium, opprettet/avsluttet og deklarert periode, objektantall, klassifikasjon, struktur, relasjoner, skjerming og bevaring/kassasjon. Sammenlignbare oversikter for samtlige arkivdeler. |
| 3 Klassifikasjonssystem | Individuelle systemer med navn/tittel, type/prinsipp, kode der relevant, beskrivelse, klasser, hierarki, innhold og tilknytninger. Ikke bare antall per arkivdel. |
| 4 Klasse | Klasse-ID, hierarki og underklasser, mapper/registreringer, tomme klasser, kombinasjoner av underklasser og innhold, relasjoner og relevante tilgangs-/bevaringsmetadata. |
| 5 Mappe | Alle relevante mapper og spesialiseringer, herunder sak/møte/generisk. Typer, saksstatus, datoer og årsfordelinger, tomme mapper, parter, merknader, presedens, kryssreferanser, skjerming, gradering, kassasjon og virksomhetsspesifikke metadata. |
| 6 Registrering | Alle relevante registreringstyper, herunder journalpost og møteregistrering. Typer, statuser, datoer, dokumenttilknytning, korrespondanseparter, avskrivninger, dokumentflyt, parter, merknader, referanser, presedens, skjerming, gradering, kassasjon og virksomhetsspesifikke metadata. |
| 7 Dokumentbeskrivelse | Dokumenttype, status, medium, tilknytning, dokumentnummer, datoer, relevante parter, merknader, skjerming/gradering, kassasjon/sletting og dokumentbeskrivelser uten dokumentobjekt, med faglig kontekst. Ikke kall alle relasjoner utover hoveddokument for vedlegg. |
| 8 Dokumentobjekt | Versjon, variant, oppgitt format og formatdetaljer, filreferanser, oppgitt størrelse, sjekksum/algoritme, konverteringsopplysninger og avstemming mot fysisk fil. Behold gyldige versjonsavhengige relasjoner, også når de ikke følger en lineær dokumentkjede. |
| 9 Dokumentfil | Unike fysiske filer, filformat/PUID, kategori, MIME, policy, størrelse, identifikasjonsstatus, filreferanser, integritet, lesbarhet, kryptering, fulltekstdekning, utelatelser og dokumentinnsyn. Skill dokumentfiler fra støttefiler og andre pakkeelementer. |

Underobjekter som arkivskaper, part, korrespondansepart, avskrivning, skjerming, gradering, kassasjon, konvertering, merknad og virksomhetsspesifikke metadata håndteres under relevant faktisk eierobjekt. De er ikke nye obligatoriske navigasjonsnivåer. Hierarki og relasjoner skal være versjonsriktige; ingen kunstige foreldre eller koblinger.

### 4.1 Faste underfaner og gjennomgangspunkter

| Underfane | Innhold og handling |
| --- | --- |
| Oversikt | Hovedtall, typer, fordelinger, avstemming, relevante diagrammer, normalinnhold, fravær og forhold som bør undersøkes. Klikk på et konkret målefelt eller en gruppe for å gå videre. |
| Metadata | Alle relevante felter/understrukturer, M-ID der dokumentert, observerte verdier, antall, forventede verdier, betingelser, normativt grunnlag, forekomster og vurderingsstatus. |
| Kontroller | Relevante individuelle DWM-/KDRS-, Arkade-, Siegfried- og øvrige resultater; faktisk observasjon før rådata. Vis kontrollens omfang, kilde, utførelsesstatus, kontrollutfall og faglig forklaring. |
| Vurderinger | Direkte og relaterte faglige registreringer, vurderte/ikke vurderte grupper, avklaringer, sjekkpunkter og historikk. Samme lagring som øvrige arbeidsflater. |

Dette er de foreslåtte faste underfanene, ikke fire obligatoriske klikk for hver egenskap. Aktuell egenskap er valgt i hovedflaten, og relevant kontekst, kontroll og vurderingshandling er direkte tilgjengelig i samme arbeidssteg. Neste kan lede til neste egenskap, ikke bare neste tabulator. Endelig informasjonsarkitektur og hvor egenskapslisten plasseres, avgjøres ved GUI-prototype og praktisk prøve.

### 4.2 Fra samlet telling til konkret forekomst og kontekst

Ved valg av en verdigruppe, et målefelt eller et funn:

1. Vis alle observerte verdier, tellere og entydig måleenhet, total og avgrensning; skill kilde mangler, felt mangler, tom verdi, faktisk null, ikke relevant, ikke kjørt og ikke materialisert.
2. Vis aktuelle forekomster sidevis, sorterbart og filtrerbart, med arkivdel, faktisk objektidentitet, tittel/nummer der relevant og kontroll-/vurderingsstatus. Unngå full innlasting av store uttrekk i GUI.
3. Åpne en felles kontekstviser med forfedre, barn og faktiske relasjoner. Eksempel: mappe, registrering, dokumentbeskrivelse, dokumentobjekt, fysisk fil, metadata og underobjekter i samme lesbare kontekst. Vis både relevante faglige felt og fullstendige tilgjengelige metadata, ikke bare et XML-utdrag.
4. Tillat eksplisitt visning av dokument og metadata samtidig, lokal skrivebeskyttet visning eller kontrollert ekstern kopi. Dokumenter avgrensninger, kryptering, manglende støtte og ukjente koblinger. Bruk identitetsverifisert kildeinnsyn; ingen åpningsforsøk ved bare radmarkering.
5. Lagre faglig vurdering på enkeltobjekt, verifisert verdigruppe, konkret kontrollforekomst eller eksplisitt delutvalg. Vis medlemskap og avgrensning før lagring. Ved stikkprøve registreres faktisk undersøkt utvalg; ikke kall dette full kontroll.
6. Gå tilbake til nøyaktig kontekst og neste relevante punkt. En lagret vurdering blir synlig i andre relevante flater og rapporter uten ny registrering.

## 5. Datagrunnlag og faglig dekning – Standard, U1, U2 og mer

Mål: minst samme faglige innholdsbredde som historiske KDRS Query Standard/U1 (hele uttrekket) og U2 (per arkivdel), samt supplerende DWM-analyser, deklarasjons-, journal- og endringsloggdata og relevante Noark-krav. U1/U2 er referanser for innhold og regresjon, ikke en normativ fasit. Historiske fastkodede kategorier eller feiluttrykk må ikke forringe faktisk observerte verdier. Avvik fra eldre uttrykk dokumenteres og vurderes mot versjonsriktig kilde før semantisk endring.

| Grunnlag | Bruk i ny arbeidsflate |
| --- | --- |
| Individuelle XPath-/KDRS-resultater og U1/U2-kart | Innholdsmålefelter, avstemminger og synlig dekningsstatus på riktig nivå/omfang. |
| Objekt-, metadata- og dokumentindekser, A270/A280 | Sidevis forekomstinnsyn, hierarki, søk, fil- og journalavstemming; ikke en påstand om at indeksert metadata allerede er validert. |
| DWM, Arkade 5, Siegfried og øvrige tekniske kilder | Separate, kildebundne resultater; samordne faglige forhold med dokumentert samsvar, uten å viske ut original evidens. |
| `arkivuttrekk.xml`, `loependeJournal.xml`, `offentligJournal.xml`, `endringslogg.xml` | Deklarert innhold, metadata, journalavstemming, skjerming og endringshistorikk; ikke automatisk full dekning fra A270 alene. |
| Noark 5 v3.1, 4.0 og 5.0, standardverdier og kravregister | Verifiser faktisk versjon, feltstier, typer, kardinalitet, betingelser, standard-/avleveringsverdier og krav-kontrollkobling. Skill XSD-validitet og normativt/faglig innhold. |
| Depotets sjekkliste, arkivskapers dokumentasjon og vurderinger | Proveniens, avtale, produksjon, periode, innholdsforståelse, avklaring og beslutningsgrunnlag. |

Kildekontrakt: [Noark-kildebiblioteket](../NOARK-SOURCE-LIBRARY.md) og `AGENTS.md` gjelder. Bruk IKAMRs konkrete kilder med dokumentert versjon, filsti og commit; uavklarte kilder og avvik må registreres. Ingen nye normative antakelser innføres i denne planen.

### 5.1 Dekning som må undersøkes videre

Dypanalysen ved avslutning av v0.2.7 har identifisert følgende generelle mangler og verifiseringsbehov. Detaljer om faktiske depotuttrekk oppbevares utenfor offentlig repo.

- Fullstendig samlet innholdsbeskrivelse med avstemt total og per arkivdel. Kompletter U2-projeksjoner for bl.a. individuelle klassifikasjonssystemer, registreringer uten dokumentbeskrivelse, merknader, kryssreferanser, presedens, dokumentflyt, gradering og virksomhetsspesifikke metadata. Ikke konstruer en per-arkivdel-fordeling fra totaler alene.
- Versjonsriktig krav- og M-ID-dekning, betinget obligatoriske metadata, faktiske alternative verdier, underobjekter og semantiske sammenhenger. Eksisterende M051–M054 og standardverdikontroller er ikke full normativ dekning.
- Journaler: kontroller metadata og offentliggjøring/skjerming, ikke bare antall og system-ID-mengder. Endringslogg: vurder endringstype, felt og historikk der data gir grunnlag; eksisterende referanse er ikke bevis på semantisk konsistens.
- Dokumentkjede: skil mellom dokumentobjekter, unike fysiske filer, gjentatte referanser og identisk innhold. Vurder dokumentmedium og arkivkontekst ved manglende dokumentobjekt. Skill oppgitt filstørrelse/hash fra målt/verifisert grunnlag.
- Dokumentbevaring: formatidentifikasjon er ikke formatkonformitet, visuell lesbarhet eller full innholdsvalidering. Fulltekstindeksering gir supplerende evidens, men utelatelser, kryptering og ekstraksjonsfeil må være lesbare og korrekt klassifisert. PDF/A-konformitet, visuell lesbarhet og faktisk konverteringskvalitet må avklares som egne kontrollområder.
- Positive tilfeller for møteregistreringer, generiske objekttyper, komplekse klassifikasjoner, papirmateriale, gradering, kassasjon, migreringer og flere Noark-versjoner må inngå i testgrunnlaget. Null observasjoner alene verifiserer ikke kontrollen.

Opprett ikke en ny parallell testkatalog for GUI. Kartlegg relevante eksisterende kontroller/egenskaper, deres faktiske tilgjengelighet og omfang, og oppdater kanonisk grunnlag når nye beregninger eller kravkoblinger verifiseres. Behold stabile ID-er. Én test kan vises på flere relevante steder, men skal ikke dobbeltelles som uavhengig kontroll.

### 5.2 Noark 5-opplæring og toveis kildeinnsyn

**Mål:** DWM skal også kunne brukes til å lære Noark 5 metodisk, ikke bare til å teste et ferdig uttrekk. Arbeidstittel «Noark 5 – opplæring og oppslag» (eventuelt «Noark 5 Wiki» / «Noark 5 for dummies» for nybegynnerveiledningen). Endelig navn og plassering avklares ved GUI-design. Opplæringsdelen er ikke en syvende obligatorisk fase i valideringen. Bruk samme navigasjonsmønster, begreper og referansemodell, med egen lesekontekst som ikke krever en aktiv jobb. Bruk GitHub Wiki til nybegynnerveiledning og teknisk dokumentasjon i `docs/` etter gjeldende repo-regler. Unngå en parallell, håndvedlikeholdt Noark-standard i Wiki eller DWM.

To likeverdige innganger:

| Inngang | Retning |
| --- | --- |
| Fra validering | Nivå, egenskap, observert verdi, forekomst eller kontrollfunn → M-ID/krav/XSD-komponent med dokumentert kobling → eksakt kildeavsnitt, metadatakatalog, vedlegg eller skjema → tilbake til samme jobb, filter og forekomst. |
| Fra opplæring/oppslag | Velg Noark 5 v3.1, v4.0 eller v5.0 → nivå eller tverrgående tema → begrep, egenskap, metadatakatalog, krav, XSD og eksempel → relevante DWM-analyser og kontroller med dekningsstatus → eventuelt vis faktisk resultat i eksplisitt valgt kompatibel jobb. |

Opplæringsveien bør ha en enkel forklaring, mer utfyllende faglig beskrivelse, kildegrunnlag og praktiske syntetiske eksempler for hvert tema. Gå Forrige/Neste gjennom de ni hovednivåene, men inkluder også underobjekter, spesialiseringer, lovlige alternative relasjoner, uttrekksdeklarasjon, journaler, endringslogg, skjerming og bevaring/kassasjon. Dokumentfil er et faglig navigasjonsnivå, ikke nødvendigvis et selvstendig Noark-XML-objekt. Vis hva feltet betyr, hvor det kan forekomme, datatype, relevante verdier og betingelser, relasjoner, hvordan det ser ut i XML og hva depotet faktisk kan kontrollere. Skille normative kilder fra pedagogiske forklaringer, lokal praksis, DAKM, historiske KDRS-tester og DWM-observasjoner.

**Versjoner/dialekter:** Velg aktiv referanseversjon eksplisitt, med valgfri sammenligningsvisning av 3.1, 4.0 og 5.0. Vis dokumenterte forskjeller i definisjon, feltstier, typer, verdilister, kardinalitet, krav og kontrollkoblinger. «Ikke kartlagt», «ukjent», «ikke relevant i denne versjonen» og «finnes ikke etter verifisert kilde» er ulike tilstander. Sammenligning må ikke endre en aktiv jobbs Noark-versjon, kjøre kontroller eller overføre resultatstatus til en annen versjon. Lokal XSD-variant og faktisk valgt referanseversjon vises særskilt når relevant.

**Direkte kildeinnsyn:** Bruk [Noark-kildebiblioteket](../NOARK-SOURCE-LIBRARY.md) og `IKAMR/digital-archive-workflow/docs/kilder/noark/noark5/`. Bevar eksakt kildeversjon, repo/commit, sti, hash og tilgjengelig anker (kravnummer, M-ID, dokumentavsnitt/tabell, verifisert PDF-side eller XSD-komponent). Gjør det mulig å åpne:

- Original hovedspesifikasjon og metadatakatalog/objektsortert metadatakatalog som PDF, relevante vedlegg og dokumenterte DOCX-arbeidskopier; for 3.1 også den originale XLSX-kravoversikten der relevant. DOCX-radanker er ikke automatisk PDF-sidetall; ikke konstruer side eller kapittel som ikke er verifisert.
- Riktig versjons `arkivstruktur.xsd`, `metadatakatalog.xsd`, `loependeJournal.xsd`, `offentligJournal.xsd` og `endringslogg.xsd`, samt tilgjengelig eksempel-XML. Gå til verifisert type, element, attributt eller komponent, ikke bare filnavnet hvis presis kobling finnes. Hold eksempelfil og normativt skjema adskilt.
- Eksisterende krav-/metadatakataloger, Standard/U1/U2-uttrykk, DWM-/Arkade-kontrollreferanser og dokumentert dekning. Et felt som forekommer i en analyse eller et kandidatoppslag er ikke bevis på at hele kravet er kontrollert. Vis manglende koblinger og utilgjengelige kilder eksplisitt.

Kildeåpning skal være skrivebeskyttet og eksplisitt. Ved manglende lokalt, verifisert kildegrunnlag kan DWM tilby lenke til eksakt Git-revisjon eller dokumentert ekstern kilde. Ikke hent «nyeste» kilder i det skjulte eller overskriv lokal referanse. Intern referansesamling og standardenes normative opphav er forskjellige; ved kildeavvik følges QA-prosessen i kildepolicyen. Kildegrunnlaget for planleggingen er kildekatalogen ved commit `8d28e312e1e38af8cb93bfe05cecef11e09af34f` og eksisterende DWM-dokumentasjon; her er filenes tilgjengelighet kontrollert, ikke alle normative utsagn eller PDF-ankre revidert.

**Gjenbruk og gap:** a49 har allerede XSD-basert metadatareferanse, M-ID-oppslag, separate 3.1/4.0/5.0-referanser, katalog/kravvisning og kontrollkandidater. Se [individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md#metadatareferanser-og-katalogoppslag). Tidligere kildebaserte kravregistre og krav–kontroll-kandidater er beskrevet i [kildebiblioteket](../NOARK-SOURCE-LIBRARY.md). Bruk blant annet `app/metadata_reference_v027_a49.py`, `app/noark5_source_document_reader_v021_a7.py`, eksisterende kravregister og `config/noark5/standards/noark5_xsd_metadata_reference.json` som utgangspunkt for kodekartlegging, uten å anta at alle ønskede oppslagsfunksjoner er ferdige. Systematisk, jobb-uavhengig opplæringsnavigasjon, toveis felt-/krav-/kontrollkoblinger, presis åpning av PDF/DOCX/XLSX/XSD og pedagogiske sammenligninger mellom versjoner er utviklings- og verifiseringsmål. Ikke bygg en ny parallell kravkatalog eller en ny valideringsmotor for dette.

Før første større implementasjon: kartlegg eksisterende referanse-ID-er, kildeankre, faktisk GUI-tilgjengelighet og manglende koblinger. Prioriter ett faglig tema som kan følges i begge retninger med verifiserte kilder, og utvid etter praktisk akseptanse. Konsept og referanseidentitet skal være med fra start; full opplæringsflate trenger ikke være del av a1.

## 6. Tverrgående sammenheng og periodevurdering

Sammenheng samler forhold som krever mer enn isolert kontroll av én metadatafordeling: deklarasjon mot innhold, journaler mot arkivstruktur, offentlig journal og skjerming, endringslogg, kryssreferanser, avskrivninger, dokumentrelasjoner, filreferanser, integritet, tegnsett, kassasjon/sletting, teknisk beskrivelse og krav-/kontrolldekning. Relevante delresultater er også tilgjengelige på objektnivå. Samme funn og vurdering gjenbrukes; ikke gjenta arbeidet som egen kontroll bare fordi det vises her.

Periodevurderingen kommer forholdsvis sent, etter at innhold og sammenhenger er gjennomgått. Datoer og årsfordelinger er likevel tilgjengelige fra første relevante nivå. Gjenbruk dagens periode- og årsdiagrammer med grupperte stolper for relevante objekttyper per år (særlig mappe, registrering, dokumentbeskrivelse og dokumentobjekt der et verifisert datogrunnlag finnes). Vis hvilken dato som ligger bak hver serie, og skill manglende år fra faktisk null. Behold lesbar hovedperiode og vis uteliggere separat.

- Skill deklarert periode i METS/arkivuttrekk, opprinnelig LABEL, registrert periode per arkivdel, faktisk aktivitet per datotype og faglig vurdert periode.
- Skill `opprettetDato`/`avsluttetDato` fra arkivperiodestart/-slutt og andre datoer; ikke utled semantisk likeverd bare fra et årstall. Systemhistorikk, migreringer, papirarkiv og arkivskapers forklaring kan være avgjørende.
- Vurder arkivdelene og sammenstill hele uttrekket. Tillat revisjon i begge retninger; totalperioden er en selvstendig faglig vurdering, ikke en ubegrunnet automatisk min/maks av alle observerte datoer.
- Endre bare depotets arbeidsmetadata/arbeids-LABEL ved eksplisitt beslutning med begrunnelse. Behold originalverdi, kildereferanse, vurderingshistorikk og separate METS-felt, inklusive `DELIVERYSPECIFICATION`. Ingen endring av Source.

## 7. Faglig fremdrift, status og kvalitetssikring

Fremdrift må dekke også normale verdier, fravær og kontroller uten avvik. Det må være mulig å se hvilke faglige gjennomgangspunkter som er utført, påbegynt, ikke utført, krever avklaring eller ikke er relevante (med begrunnelse). Ikke likestill antall analyser, antall funn og antall faglig gjennomgåtte punkter.

Hold fire dimensjoner adskilt:

| Dimensjon | Hva den beskriver |
| --- | --- |
| Teknisk utførelse | Kjørt/ikke kjørt, feil under utførelse, kilde- og omfangsdekning. |
| Kontrollresultat/observasjon | Faktisk telling, avvik, teknisk PASS/ERROR der kontrollen har slikt utfall, eller vanlig analyse uten pass/fail. |
| Faglig behandling | Gjennomgangsstatus, merknad, vurdering, avklaring, begrunnet utvalg og historikk. |
| Depotbeslutning | Eksplisitt innstilling og godkjenning/ikke godkjenning for bestemt leveranse eller arkivdel, separat fra de tre øvrige. |

Der samme forhold fremkommer i DWM og Arkade, skal originalfunnene bevares. Samordning kan gjøres når kilde, revisjon, kontrollsemantikk, objekt, felt, verdi og omfang er verifisert. Vis medlemsfunn og tell tekniske poster, forekomster og faglige forhold separat. Ingen automatisk statusarv eller sletting av funn. Gjenbruk eksisterende kildebundne enkelt-/samlingsvurderinger, DAKM der konfigurert og sjekklisteregisteret. Ny fremdriftsmodell må avklares mot eksisterende status-/lagringskontrakter; ikke etabler ny parallell registrering.

### 7.1 Systematisk og problemorientert gjennomgang

Elarkivaren må kunne velge enten full innholdsgjennomgang eller en rask problemorientert førstegjennomgang, gjerne først, og skifte mellom dem uten å miste arbeid eller endre underliggende data. Bruk samme nivåer, egenskaper, evidens, vurderinger og rapporttjeneste; ingen egen kontrollmotor eller separat fagregister for problemoversikten. Vis også problemer på tvers av nivåene, journaler, leveranse, periode og sjekkliste slik at alvorlige forhold ikke først oppdages sent i en lineær gjennomgang.

**Bevar etablerte vurderingsbegreper.** Brukerens eksempler «Godkjent», «Godkjent med avviksbeskrivelse» og «Må kvalitetssikres» skal ikke fjernes eller erstattes med nye begreper ut fra denne planleggingen. De skal forstås i den konkrete eksisterende vurderingskonteksten, ikke som en maskinell observasjon eller automatisk depotbeslutning. Dokumentasjonen av faktiske statusfamilier og koder i [Faglig kontroll og rapportering, punkt 6.4](../quality/NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md) gjelder. Før GUI-endringer kartlegges nøyaktig eksisterende etiketter, lagrede koder, nivå/omfang, begrunnelseskrav, livssyklus og rapportmottaker. Det er ikke verifisert at brukerens tre etiketter finnes ordrett i alle nåværende flater. Ingen ny enum, statusmigrering, automatisk oversettelse, omdøping eller endring av betydning er vedtatt. «Godkjent» for en faglig delvurdering må ikke vises som om hele leveransen er formelt godkjent. Eventuell terminologiavklaring gjøres sammen med brukeren.

Skill mellom disse filtrerbare dimensjonene, med opplysninger fra eksisterende autoritative registre:

| Dimensjon | Eksempel og betydning |
| --- | --- |
| Observerte kontrollresultater | Original `PASS`, `ERROR`, `WARNING`, `NOTE` der kilden bruker dem; faktisk verdi, telling, fravær og usikker/ikke tilgjengelig dekning. Ikke omskriv kildekodene. |
| Problemorientert utvalg | Arbeidsfiltre som «Avvik», «Må undersøkes» og «Merknad» er foreløpige forslag, ikke nye lagrede statusverdier. Utvalget kan bygge på dokumenterte tekniske funn, manglende kontrollgrunnlag og registrerte faglige forhold. Vis hvorfor raden inngår. |
| Faglig prioritet / mulig konsekvens | Kandidat til tidlig undersøkelse, eventuelt dokumentert alvorlighetsgrad. Opprinnelig teknisk alvorlighetsgrad og faglig betydning er forskjellige. Ukjent prioritet er ikke lav prioritet. Ingen ny fast alvorlighetsskala er vedtatt. |
| Faglig behandling og merknader | Eksisterende faglige typer, vurderingsstatus, begrunnelse, livssyklus, fremdrift, direkte og relaterte registreringer. Eksempelvis må kvalitetssikres, dokumentert avvik, akseptert avvik og merknad der gjeldende register har slike valg. |
| Beslutning | Eksplisitt videre behandling, avklaring, innstilling eller depotbeslutning på riktig nivå. Separat fra funnfilter og vurderingsstatus. |

Filter skal kunne kombineres med jobb, arkivdel, objektnivå, egenskap, kontrollkilde og faglig status. Vis total, filtrert antall, manglende/usikkert grunnlag og gjenstående faglig gjennomgang hver for seg. Avklarte eller aksepterte avvik kan skjules i aktiv problemoversikt, men behold originalfunn og historikk, og gjør dem tilgjengelige i ufiltrert visning. Ikke presenter fravær av synlige problemer som bevis på full dekning eller godkjenning. Felles problemoversikt bør kunne navigere direkte til riktig egenskap, faktisk forekomst og kildereferanse og derfra tilbake. Forrige/Neste følger synlig utvalg når problemfilteret er aktivt; full gjennomgang skal fortsatt være tilgjengelig og ikke markeres utført ved filtrering.

**Tidlig vurdering av videre behandling:** Eksempler på forhold som kan være avgjørende er feil leveranseidentitet, vesentlig manglende avtalt innhold, uleselig arkivstruktur, omfattende manglende dokumentfiler/brutte relasjoner, verifisert integritetsproblem eller manglende dokumentasjon som hindrer forsvarlig tolkning. De er undersøkelseskandidater, ikke nye normative eller automatiske avvisningsregler. Teknisk `ERROR` er ikke nødvendigvis alvorlig depotfaglig avvik; en vanlig analyse kan også avdekke et vesentlig problem. Elarkivaren skal kunne velge å fortsette, avvente avklaring eller avslutte gjennomgangen med begrunnet innstilling om nytt/korrigert uttrekk, innenfor eksisterende vurderings-/beslutningskontrakter og depotets myndighet. Bevar valgt omfang, årsak, kilder, vurderinger, ansvar og hvilke områder som ikke er gjennomgått. En tidlig stopp må ikke skjule restarbeid eller registrere det som gjennomgått, slette historikk, endre Source eller innebære automatisk destruksjon. KS- og beslutningsgrunnlag må kunne produseres på dette avgrensede grunnlaget med tydelig ufullstendighet; formell beslutning er en eksplisitt separat handling.

**Før implementasjon:** Kartlegg eksisterende analyser og kontroller, faglige registreringer, dokumentasjonsmangler og dekningsstatus mot de ni nivåene og tverrgående temaene. Registrer hvilke forhold som faktisk kan fremheves tidlig, hvilket kildegrunnlag som kreves, og hvordan de kobles til eksisterende vurderinger. Etabler en testbar leseprojeksjon før eventuell ny lagring. Avklar filteretiketter og prioriteringsregler med elarkivaren; ikke erstatt de eksisterende vurderingsnivåene med løst foreslåtte kategorier.

## 8. Rapporter og bevaring som produkt av gjennomgangen

| Leveranse | Grunnlag |
| --- | --- |
| Innholdsvedlegg for hele uttrekket | Felles faktagrunnlag fra nivå 1–9, U1 og supplerende analyser. |
| Innholdsvedlegg per arkivdel | Samme egenskaper med dokumentert arkivdeltilhørighet; avstemming mot total, eventuelt felles/ukjent omfang separat. |
| Teknisk evidensvedlegg | Originale kontrollresultater, verifisert proveniens, versjon, omfang og avstemminger. |
| Periodevedlegg | Deklarerte/observerte/vurderte datoer, årsprofil, begrunnelser og historikk. |
| KS-rapport | Relevante funn, avklaringsbehov, kommentarer og spørsmål til arkivskaper, valgt for aktuell mottaker. |
| Godkjenningsgrunnlag/-rapport | Leveranseopplysninger, proveniens, komplett relevant sjekkliste, vurderinger, eventuelle forbehold og eksplisitt beslutning. |
| Bevaringsgrunnlag | Identifisert leveranseversjon, dokumentasjon, evidens, svar, beslutninger og rapportmanifest; videre i eksisterende DIAS/AIP-løp etter faglig godkjenning. |

Gjenbruk eksisterende rapportmotor og registre. Forhåndsvisning skal vise det faktisk valgte rapportinnholdet, inklusive valgte enkelt-, samlings- og objektvurderinger, sjekkpunkter og mottakervalg, ikke bare opptelling. Store rapporter kan vises sidevis. Skill intern komplett evidenspakke fra utleverbar KS-rapport. Eksplisitte mottakervalg og skjermingskontroller er nødvendige; ikke del hele interne Work-pakken som standard. Rapportutkast, formell beslutning og AIP-finalisering er ulike handlinger.

## 9. Innfasing fra v0.3.0-a1 – foreslått gjennomføringsorden

Retningen er vedtatt for neste utviklingsløp; nedenstående etapper er forslag til avgrensning, ikke en bindende versjonsliste. Diskuter konkret GUI og omfang før kode skrives. Første etappe bør gi en liten, testbar vertikal arbeidsflyt i stedet for en stor samtidig ombygging.

| Etappe | Innhold / akseptanse |
| --- | --- |
| Forberedelse | v0.2.8 er pushet og praktisk feilretting rapportert. Bevar eksisterende testkjøring, kilder og vurderinger. Kartlegg videre faktiske statuskoder, GUI-etiketter, problemfiltre og kilde-/kontrollkoblinger. |
| Første GUI-inkrement (a1) | Egen arbeidsflate, nivå 0–9, omfang, Forrige/Neste, visningsfiltre, lagrede måleverdier, KS-sidevisning og referanseoppslag. Innhold er første aktive hovedfane; øvrige faser kommer senere. Vurderinger registreres i eksisterende redigerere. Praktisk delakseptanse av åpning, nivå 0–9, hovedtall og arkivdel-/metadataomfang er rapportert. Se [implementasjonskontrakten](../quality/NOARK5-VALIDERINGSARBEIDSFLATE.md). |
| Presentasjonsinkrement (a2) | Ikke skjul data eller hovedfaser. Kompakt helhetsoversikt i tillegg til full måleverditabell; lesbare detaljer med råvisning, KS-grupper og enkeltfunn, kildebundet Arkade/Siegfried-grunnlag, arkivdelsammenligning og fem årsserier. Metadata og Vurderinger åpner/gjenbruker etablerte arbeidsflater. Øvrige hovedfaser kan velges, men er merket som ikke integrert. Test på faktisk Work før praktisk akseptanse. |
| Innholdsdekning | Utvid samme mønster til alle nivåer og relevante underobjekter. Fullstendig total/arkivdel-projeksjon, verdier, kontrollresultater, kontekst, samlingsvurdering og faglig fremdrift; gapkart og syntetiske regresjonsdata. |
| Opplæring og kildeinnsyn | Gjenbruk samme navigasjon og referanser i jobb-uavhengig læringsvei og ved kildeinnsyn fra faktisk funn. Verifiser toveis koblinger og konkrete kildeankre for 3.1/4.0/5.0. Innfases gradvis, ikke krav om komplett opplæringsflate i a1. |
| Sammenheng og periode | Samle tverrgående kontroller, journaler/endringslogg og relasjoner. Gjenbruk periodevisninger og innfør begrunnet periodevurdering sent i gjennomgangen. |
| Sjekkliste og leveranse | Integrer eksisterende sjekkliste gradvis i hovedfasene, koble dokumentasjon og evidens, bevar historikk og mottakervalg. Krav til leveransedokumentasjon og beslutningsgrunnlag er en del av designet fra start selv om full GUI-integrasjon kommer senere. |
| Godkjenning, rapport og bevaring | Samlet restarbeid, avklaringer, faglig innstilling, faktisk rapportforhåndsvisning, innholdsvedlegg og videre bevaringsgrunnlag. Ikke automatisk godkjenning eller AIP. |
| Akseptanse | Små og store representative uttrekk, ulike Noark-versjoner/objekttyper, native Qt/Windows og skjermstørrelser. Ingen nye omkjøringskrav for ferdige jobber. Verifiser rapporter, kildebinding, mottakerisolasjon og gjenåpning. |

### 9.1 Forholdet til de 32 tidligere backlogpunktene

Eksisterende punktnumre nedenfor er arbeidsdialogens numre fra praktisk a64-akseptanse, ikke nye formelle krav-ID-er. Ved implementasjon kobles de til eksisterende GUI-/NAV-/YT-krav. Denne tabellen erstatter rekkefølgen, ikke kravene eller den dokumenterte statusen i backlogen.

| Tidligere punkt | Plass i ny strategi |
| --- | --- |
| 1–7 | Felles filinnsyn, programvalg, utelatelser, omfang, indeksstatus, eksport. Gjenbruk som detalj- og evidensfunksjoner i innhold/sammenheng; egne indeksforbedringer ved dokumentert behov. |
| 8–12 | Uavhengig jobbinnsyn under kjøring, korrekt kjørestatus, ressursanslag og direkte indeksstart. Behold som separat arbeidsflyt-/indeksbacklog; ikke en generell omlegging av Enkel modus i valideringsinkrementet. |
| 13, 19 | Responsiv, stabil arbeidsflate, panelbredder og native Qt/DPI; bygg inn i felles GUI-mønster. |
| 14–17, 24 | Faglig inngang, veiledet innhold, hierarki og arkivdelsoversikt; utgjør kjernen i ny valideringsflate. |
| 18, 20–23 | Felles merknader og faglig status, lesbar kontekst, forekomster, samordning av funn og oppdatering etter lagring; gjenbruk på tvers av fasene. |
| 25–29 | Rapportprosess, full forhåndsvisning, lesbar rapportering, faktiske mottakervalg og rapportmappe; integreres i siste faser. |
| 30–31 | Skill utførelse fra observasjon og faglig vurdering; åpne konkrete analyser og evidens. Grunnkontrakt for alle nivåer. |
| 32 (P0) | Rettet i v0.2.8: callback overskygget `QDialog.done()`. Releaseansvarlig rapporterer bestått fulltest og praktisk opprinnelig feilsekvens. Behold regresjonsvern og bred GUI-akseptanse. |

Ikke avskriv andre eldre backlog-, GUI-, NAV- og ressurskrav. OCR, flere ekstraksjonsformater, adaptiv ressursstyring, portabel fulltekst og større arkitekturarbeid har egne behov og beslutningsløp. Ingen garanti om at alle oppgaver blir del av v0.3.0.


### 9.2 Ergonomi, stabilitet og eldre resultatgrunnlag (besluttet etter praktisk a2)

Praktisk a2 viste at nivå-0-hovedtall, lagret Siegfried-inventar, PUID-grupper,
årsserier og eksplisitt A29-arkivdelkobling er nyttige. Fremdeles er flere
arbeidsflater kun innganger til etablerte redigerere. Behold dem og alle
opprinnelige måleverdier tilgjengelige; ikke erklær alle seks fasene ferdig.

**Felles GUI-prinsipp:** Brukeren skal kunne arbeide effektivt på både liten
skjerm og bredskjerm, uten kontinuerlig manuell flytting av splittere. Bevar
siste vindusposisjon, størrelse, skjerm og maksimert tilstand per arbeidsflate;
ved endret skjermoppsett plasser vinduet sikkert innenfor tilgjengelig område.
Bruk Setup-standard for automatisk plassering, detaljer til høyre eller under,
med lokal overstyring. Autojustering skal ta hensyn til faktisk synlig
innhold, antall rader, kolonnebredder, skrifttype og tilgjengelig areal, ikke
endre rammer ved hvert radvalg. Husk eksplisitte manuelle valg separat per
orientering; Tilpass visning skal kunne beregne på nytt og Standardoppsett
fjerne lokale overstyringer. Årslisten og søylediagrammet skal ha egen
splitter. Fontkontroll A−/A+ og tastatursnarvei skal gjelde arbeidsflaten.
Lagre bare lokale GUI-preferanser, ikke i jobbliste eller Work. Gjenbruk
prinsippet gradvis i øvrige DWM-flater; ikke endre velfungerende Enkel modus
for å innføre dette i validering. Ingen data/faner fjernes.

**Navigasjon og faglig innhold:** Ved nivåbytte vis relevant oversikt eller
sist valgt underfane for det aktuelle nivået. Omfang og visningsfilter beholdes.
Årsfordeling er uttrykkelig dato-/objektserier for valgt omfang, ikke fysisk
filår. Dokumentfilnivået skal vise både hovedtall, fysisk inventar, entydig
arkivdelkoblede filer, PUID-/formatfordeling, avstemminger, integritet,
formatvurdering, A270/A280-dekning og faglige registreringer der det finnes
verifisert grunnlag. Oppslag fra en gruppe til faktiske filer, deres
objekter og vurderinger; ikke bland filidentifikasjon og formatkonformitet.
PUID-tabellmål: PUID, kategori, format, MIME, antall, andel, formatvurdering
og faglig vurdering. Ukjente/utelatte, felles eller ikke entydig koblede
filer skal ha egne forklaringer. Fullt inventar for hele uttrekket må ikke
arves som arkivdeltall. Behold eksisterende dokumentregister og PUID-flate,
ikke opprett et nytt autoritativt register. Metadata og Vurderinger skal
utvikles til integrerte arbeidsflater; separate detaljvinduer beholdes.

**Synlig fremdrift og sikkerhet:** En eksplisitt A29-, A270- eller A280-
handling skal vise start, aktuell fase, faktisk teller og medgått tid; total
og prosent bare når de er kjent. Skille fullført filbehandling fra ferdig
verifisering. Avbrutt, feilet og fullført skal være egne vedvarende meldinger
inntil ny eksplisitt handling. Ingen falsk avbrudds- eller fullføringsstatus
etter mislykket oppstart. Qt-callbacks skal ikke overskygge innebygde signaler
eller metoder; native regresjon må starte og avslutte faktiske arbeidstråder.
Ikke endre eller nullstill hovedkontroller for å rette en GUI-feil.

**Kompatibilitet er et eksplisitt utviklingskrav:** DWM må åpne Work som er
produsert med eldre app-, test-, rapport- og indeksversjoner. Hold disse fire
versjonsdimensjonene adskilt fra Noark-versjon og kildecommit. Kartlegg
historiske kontrakter per evidenstype og lag testfixtures for hver faktisk
støttet variant. Bruk versjonsbestemte, lesende adaptere der semantikken er
verifisert. Bevar original rapport, kontroll-ID/definisjon, kjørings-ID,
jobb-UID, hash, omfang og vurderingshistorikk. Ikke gi gamle måleverdier ny
betydning eller sett manglende felt lik null. Gammelt grunnlag som ikke har
nyere attestasjon må skilles fra dokumentert avvik, ikke kjørt, uleselig og
motstridende grunnlag. Forklar hvilken kilde og hvilken binding som mangler;
ingen automatisk godkjenning, omkjøring, omskriving eller kildebytte. Avledet
register kan bygges på nytt etter uttrykkelig valg fra verifisert grunnlag;
bevar eldre revisjoner og kontroller avbrudd. Hvis ny kontroll faktisk er
nødvendig, vis hvilken deljobb, hvorfor og hva den vil tilføre før oppstart.
Bakoverkompatibilitet verifiseres med representativt eldre Work og nåværende
Work på flere klienter og med ulike Noark-versjoner. Dette er et mål, ikke
løfte om at alle historiske rapportformater allerede støttes.

**Standardtekster:** Prioriter eksisterende DAKM-/standardtekstgrunnlag for
faglige vurderinger, avviksbeskrivelser, avklaringer til arkivskaper,
sjekkliste, betingelser og godkjenningsdokumentasjon. Forslag skal være
redigerbare og knyttet til valgt kontroll, M-ID, versjon og faktiske
observasjoner der det er mulig. Skille standardtekst, konkret evidens,
brukerens vurdering, mottaker og endelig beslutning. Ikke generer en
godkjenning eller skriv en vurdering uten elarkivarens eksplisitte valg.
Gjenbruk eksisterende registre og rapportmottakere; ingen parallell
standardtekst- eller merknadsdatabase uten særskilt beslutning.

A3 prioriterer stabilitet ved indeksstart, felles lokale GUI-preferanser i
Faglig validering, nivåbytte, A29-fremdrift, lesbar PUID-presentasjon og
bedre kilde-/kompatibilitetsdiagnostikk. Se faktisk implementasjon og
restarbeid i [arbeidsflatedokumentet](../quality/NOARK5-VALIDERINGSARBEIDSFLATE.md),
[GUI-ToDo](GUI-TODO.md) og [konsolidert backlog](DWM-BACKLOG-CONSOLIDATED.md).

## 10. Akseptansekriterier og styring

- Operatøren kan åpne en eksisterende, teknisk behandlet jobb og gå gjennom valgt nivå, metadata, kontrollresultat, forekomst, kontekst og vurdering uten å måtte kjenne interne motornavn eller omkjøre uttrekket.
- Problemorientert og systematisk gjennomgang kan byttes uten tap av kontekst eller vurderinger. Dokumentert tidlig stopp gir et avgrenset beslutningsgrunnlag med synlig ikke gjennomgått omfang; ingen automatisk avvisning eller godkjenning. Eksisterende faglige etiketter, koder og historikk bevares.
- Noark 5-opplæring kan gjennomføres uten aktiv jobb. Fra et verifisert metadata-/kontrollresultat kan brukeren gå til riktig versjon, kildefil og anker og tilbake; fra et kildeoppslag kan relevante faktisk kartlagte DWM-analyser og kontroller finnes. Manglende koblinger vises uten falske normpåstander. Referanseversjon endrer ikke jobbversjon eller resultater.
- De seks fasene har tydelig omfang og fremdrift. Bytte av arkivdel/nivå, avbrutt arbeid og gjenåpning bevarer korrekt kontekst og vurderinger. Vindu, filviser og navigasjon fungerer på native Qt, også ved avbrutt innlasting og gjentatt åpning/lukking.
- Data-/kontrolldekning dokumenteres for hele uttrekket og per arkivdel, med manglende/usikker/ikke relevant dekning separat. Kryssjekk summer og identiteter mot faktiske kilder, inkludert felles/ukjent omfang. Ikke skjul feil eller manglende kontroller bak aggregert status.
- Ingen regresjon i eksisterende Enkel/Avansert kjøring, jobblister, Source/Work, A270/A280, rapportmotor, kildeidentitet, vurderingshistorikk eller mottakervalg. Full `test.bat`, delta-preflight, release-gate og praktisk akseptanse etter gjeldende repo-regler; rapporter reelt utførte tester.
- Syntetiske tester og godkjente lokale data brukes med tydelige begrensninger. Offentlig repo kan inneholde vurderte, ikke-sensitive uttrekkseksempler og aggregater; identifiserende eller taushetsbelagt innhold, rålogger med personopplysninger og uvedkommende interne metadata oppbevares lokalt. Se publiseringsreglene i AGENTS.md.
- Gjeldende dokumentasjon og backlog oppdateres med faktisk implementasjons- og verifiseringsstatus per inkrement. Ikke erklær full Noark-dekning, ferdig godkjenning eller bevaring før dette er dokumentert.

## Relaterte fag- og utviklingsdokumenter

- [Depotets sjekkliste og leveransedokumentasjon](../quality/DEPOT-SJEKKLISTE-OG-LEVERANSEDOKUMENTASJON.md)
- [Faglig kontroll og rapportering](../quality/NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md), [individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md), [depotpresentasjon og vurdering](../NOARK5-DEPOT-PRESENTATION-AND-ASSESSMENT.md)
- [Objektnavigasjon](../quality/NOARK5-OBJEKTNAVIGASJON.md), [detaljnavigasjon](../gui/DETALJNAVIGASJON-OG-INNSYN.md), [dokumentfulltekst og indeksering](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md)
- [Konsolidert backlog](DWM-BACKLOG-CONSOLIDATED.md), [GUI-ToDo](GUI-TODO.md), [utviklingsregler](../DEVELOPMENT.md), [delta-preflight](../DELTA-PREFLIGHT.md), [Noark-kildepolicy](../NOARK-SOURCE-LIBRARY.md)


### Implementert del av a21 – kanonisk kontrolldekning

Faglig kontrolldekning finnes i Analyse og Kanoniske resultatdata. Den
avleder én kjørings kontrollrader fra eksplisitt valgt kanonisk indeks,
viser utførelsesstatus og faktisk måling/ekstern rapport separat fra
godkjenning, og åpner verifisert individuell evidens direkte. Katalogen
er nevner for referansedekning, ikke normativ kravdekning. Ukjent
historisk kildeversjon og manglende bevis forblir ukjent. Full
faglig kobling og innholds-/relasjonsdekning videreføres i
[faglig kontroll og rapportering](../quality/NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md)
og backlog. Ingen endring av arkivuttrekk eller kontrollmotorenes
historiske testdefinisjoner.


## Videreføring etter v0.3.1-a4

Se [roadmap](../TODO-ROADMAP.md) og [backlog](DWM-BACKLOG-CONSOLIDATED.md) for gjeldende milepælsplan. A4 ruter lagrede funn til hovedområder uten å innføre nye normative regler.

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
