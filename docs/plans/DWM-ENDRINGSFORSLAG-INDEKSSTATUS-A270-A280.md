# DWM – endringsforslag for indeksstatus og klargjøring (A270/A280)

**Dato:** 2026-12-17  
**Revisjon:** 4 – implementering og akseptanse for v0.3.1-a33  
**Utgangspunkt:** v0.3.1-a32, dev-0.3.1-alpha, commit `60303fd4a4fff6ed468b6b6c841b55bfe597a22b`  
**Status:** Implementert i a33-delta (QA-12); praktisk sluttakseptanse gjenstår. Funksjonell indeksretting før GUI-forbedring; release utsettes til sluttakseptanse (QA-07).  
**Foreslått plassering:** `docs/plans/DWM-ENDRINGSFORSLAG-INDEKSSTATUS-A270-A280.md`

## Implementeringsstatus a33

- Ved passiv åpning vises lokal historisk observasjon eller historisk
  kjøremarkør/ukjent. Ingen automatisk fullverifisering av indeksene.
  Ved fulltekstsøk og eksplisitt oppdatering med dokumentinnhold valgt
  utføres eksisterende nødvendige kontroller.
- Store utvides med strukturerte aggregater, knyttet til eksakt
  observasjon. Eldre cache er lesbar; manglende aggregater gir ukjent
  dekning frem til eksplisitt oppdatering. Ny klient uten lokal cache
  får ikke automatisk Work-kvitteringsimport; eksplisitt
  kvitteringsfunksjon beholdes.
- A270/A280-paneler tilpasses bredden, statusroller skiller historisk
  fra kontrollert, og dekning vises med avstemte tall og proporsjonal
  stolpe. Separate tekniske detaljer kan åpnes. Direkte feilfilter
  gjenbruker eksisterende dokumentdekning i lesemodus.
- Ingen endring i Source, depotbeslutning eller rapportkontrakt.
  Testmatrisen nedenfor beholdes som akseptansekrav; native Windows,
  store Work, annen klient, skjermbredder og avbrudd må verifiseres.

## 1. Bakgrunn og mål

Dialogen «Indeksstatus og klargjøring – valgfritt etterarbeid» gir nyttig teknisk informasjon, men blander kjørehistorikk, kildeverifisering, fullføring, tekstdekning og teknisk diagnostikk. Statusen «Gjennomgått – med feil» kan oppfattes som at uttrekket eller hovedkontrollen har feilet, selv når en gyldig dokumentfulltekstindeks er ferdig.

Målet er å gjøre dialogen lesbar for en vanlig bruker, samtidig som ekspertbrukeren beholder tilgang til alle eksisterende detaljer, rapportbindinger, kvitteringer, kontrollpunkter og logger.

A270 (metadatasøk) og A280 (dokumentfulltekst) er separate, valgfrie indekser. De skal ikke forveksles med Noark 5-validering, A29-dokumentregister, behandling av KS-funn eller depotvurdering. Manglende fulltekstdekning er ikke i seg selv en grunn til å blokkere faglig godkjenning eller DIAS AIP-bevaring. Eventuelle underliggende dokumentfeil vurderes separat i relevant kontroll.

## 2. Eksempel på dagens situasjon

| A280-utfall | Antall | Andel av inventar |
|---|---:|---:|
| Med indeksert tekst | 3 618 | 97,89 % |
| Tomt tekstresultat | 8 | 0,22 % |
| Beskyttet | 18 | 0,49 % |
| Format ikke støttet | 49 | 1,33 % |
| Fil-/ekstraksjonsfeil | 3 | 0,08 % |
| Totalt behandlet / inventar | 3 696 | 100 % |
| Gjenstående | 0 | 0 % |

Eksemplet viser 100 % behandling, men 97,89 % dokumenter med indeksert tekst. Av de 78 dokumentene uten indeksert tekst har bare tre registrerte ekstraksjonsfeil. En tidligere vellykket kjøremarkør og senere verifisering med feilregistreringer er derfor ikke nødvendigvis motstridende.

Andelen med tekst sier ikke at all tekst i hvert dokument er hentet ut. Begrenset tekstuttrekk må rapporteres separat. Prosentene avrundes uavhengig.

## 2.1 Praktisk tilleggsobservasjon: rask åpning og historisk status

En separat klienttest av a32 med tre tidligere kontrollerte uttrekk (samlet om lag 632 000 dokumentfiler) viser at en ordinær åpning fra trinn 4 kan starte full SHA-256-verifisering av en eksisterende SQLite-indeks (~1,12 GB) selv om alle etterarbeidsbokser er tomme og «Oppdater status alle» ikke er valgt. Etter 33 sekunder var ca. 136 MB verifisert. Dette er lesende verifisering, ikke ny indeksbygging. Tidligere indeksstatus var A270 klargjort for alle tre og A280 ikke startet; dette er historikk, ikke ny verifisering. Ordinær hovedkontroll var tidligere fullført. Observasjonen er et klientrapportert symptom, ikke en ny måling i dette planarbeidet.

**Kildekontroll på eksakt a32-commit:** `gui_qt/insight_preparation_v027_a52.py` (open_index_dialog med started=dialog.initial_status) kobler til `IndexBatchDialog.initial_status` i `gui_qt/index_batch_v027_a54.py`. Ved ufullstendige observasjoner kalles `self.refresh_all()` eksplisitt fra initial_status. Dette forklarer hvorfor kald åpning eller bare én manglende observasjon kan starte en kostbar statuskontroll. `refresh_all` må beholdes som brukerbestilt full verifisering. I `app/insight_search_v027_a54.py` kaller `load_basis(live=True)` også `docs.make_plan` og `docs.status` ved tilkoblet Source uten å ta hensyn til om dokumentfulltekst faktisk er valgt. GUI `gui_qt/insight_search_v027_a54.py` bruker load_basis ved «Les indeksstatus» og før søk dersom basis mangler. Dette muliggjør unødvendig dokumentinventering ved bare metadatasøk.

Eksisterende `app/index_observation_v030_a19.py` har klientlokalt Store med UID/Work/operasjon/rapport/revisjon/policy/type og historisk observasjon; `gui_qt/index_projection_v027_a55.py` leser denne. Bruk denne sammen med avgrenset lesing av eksisterende Work-kvitteringer; ikke innfør nytt parallelt statuslager. Uttrykket «Valgt indeksjobb og autoritativ Work-identitet er forskjellige» er rapportert tidligere; grunnårsak for faktisk Work er ikke verifisert. En tidligere traceback ved avbrutt dokumentinventering må regresjonstestes, ikke antas å være reprodusert i a32.

## 3. Endringsforslag

### 3.0 Funksjonell indeksretting – førsteprioritet (P0 / a33)

- Åpning, gjenåpning, restart, radvalg og valg av etterarbeid skal kun lese små, avgrensede eksisterende historiske observasjoner/kvitteringer. Ingen automatisk full SHA-256, XML-lesing, dyp SQLite-kontroll, dokumentinventering eller indeksbygging, heller ikke i en skjult bakgrunnsarbeider. Ufullstendig historikk skal vises som ukjent med årsak, ikke utløse refresh_all.
- Gjenbruk eksakt UID, Work, rapportbinding, indeksrevisjon og policy. Ikke tilordne annen jobbs status. Historisk utfall, siste verifiseringstidspunkt og dekning skal gjenfinnes etter restart når lagret; manglende kvittering, frakoblet Work, endret identitet og policykonflikt merkes eksplisitt. Ingen status skal oppgraderes til nyverifisert ved hjelp av mtime, størrelse eller tidligere kvittering.
- «Oppdater status alle» skal fremdeles utføre full kryptografisk/integritetskontroll på uttrykkelig bestilling i eksisterende avbrytbare arbeider. Forhåndskontroll valgte undersøker bare valgte operasjoner og nødvendige avhengigheter. Start/fortsett beholder eksisterende sikkerhetskrav, valg, reservasjoner og kontrollpunkter; status er aldri starttillatelse.
- Innsyn skiller metadata-/objektsøk fra dokumentfulltekst. Les historisk status lett; verifiser nødvendige metadataindekser og objektgrunnlag før faktisk søk. Utsett dokumentplan, inventering og nødvendig dokumentverifisering til dokumentfulltekst er valgt og skal brukes eller eksplisitt klargjøres. Ikke svekk kilde-/revisjonsbinding, tilgangsvern eller integritetskrav for faktisk bruk. Behold portable/ikke-skrivbare innsynsmodi og eksplisitt revisjonsvalg.
- Kontrollerte avbrudd skal ikke gi ubehandlet traceback, falsk fullføring eller overskrive siste vellykkede kvittering. Behold reelle feil og fase/årsak i eksisterende logg og diagnostikk, med tillattfeltbasert eksport. Lukk under arbeid og gjenåpning må være trygt i native Qt. Avbrudd er forespurt til arbeid faktisk er avsluttet.
- Samme autoritative statusgrunnlag i 4. Oversikt, 5. Uttrekksoversikt, Enkel/Avansert, indeksstatus og Innsyn; ingen automatisk ny ordinær kontroll eller endring av Source. Behold statusoppfriskning etter eksplisitt operasjon og riktig jobbskifte.

Den tekniske årsaken til automatisk full verifisering er identifisert i a32-koden. Kvitteringsformat, historisk status på annen klient, full aktiv installasjonskjede og faktisk Work-identitet må kartlegges og testes før kodeendring. Tidsmål for historisk åpning: normalt 1–2 sekunder på testmaskin med tilgjengelig lokal status; ikke en hard grense for blokkert nettverks-I/O eller en påstand om målt ytelse. Instrumenter tunge funksjoner i regresjonstester i tillegg til tidsmåling. Ingen ny indeksmotor eller parallell statusmodell.

### 3.1 Skill statusdimensjonene (P1)

Vis følgende som selvstendige opplysninger:

- **Kjørefase:** Ikke startet, pågår, avbrutt, fullført eller feilet.
- **Indeksgrunnlag:** Verifisert, ikke verifisert, mangler, utilgjengelig, skadet eller utdatert.
- **Dekning (A280):** Antall behandlet, dokumenter med tekst, gjenstående, begrenset uttrekk og antall per utfall.
- **Historikk:** Siste registrerte kjøring, tidspunkt og resultat, tydelig adskilt fra nåværende verifisert status.

Foreslåtte korte statustekster og semantiske farger:

| Situasjon | Visning | Fargeprinsipp |
|---|---|---|
| Gyldig, ferdig indeks uten kjente begrensninger | Verifisert | Grønn |
| Gyldig, ferdig indeks med utelatelser/begrensninger | Verifisert – begrenset dekning | Gul |
| Gyldig, ferdig indeks med fil-/ekstraksjonsfeil | Fullført med ekstraksjonsfeil | Oransje/advarsel |
| Pågående arbeid | Pågår | Aktiv/informasjon |
| Historisk status uten ny kontroll | Sist registrert – ikke nyverifisert | Nøytral |
| Avbrutt eller delvis arbeid | Delvis – kan kreve oppfølging | Advarsel |
| Ikke valgt / mangler | Ikke tilgjengelig | Nøytral |
| Feilet kjøring, skadet indeks eller integritetsfeil | Feilet / ikke verifisert | Feil |

Tabellen er et forslag til presentasjon, ikke en ny teknisk statusmodell. Eksisterende DWM-statuspalett og felles komponenter skal gjenbrukes; eksakte farger avstemmes mot dokumenterte designprinsipper. Farge må aldri være eneste statusindikator. En skadet eller utdatert indeks skal ikke fremstilles som verifisert.

### 3.2 Oppsummering først, detaljer ved behov (P1)

Behold jobblisten og avkrysning for A270/A280. For valgt jobb vis en oversiktlig oppsummering:

- A270: verifiseringsstatus, tidspunkt, antall objekter og indekserte verdier.
- A280: behandlet/inventar, dokumenter med tekst (antall og prosent), gjenstående og utfall.
- Kort forklaring når indeksgrunnlag eller dekning har begrensninger.
- Tydelig inngang til dokumentdekning og Innsyn.

Eksempel på hovedtekst:

> A270: Verifisert – 11 694 objekter.  
> A280: Fullført – 3 696 av 3 696 behandlet.  
> 3 618 (97,89 %) med indeksert tekst. 3 ekstraksjonsfeil.  
> 75 øvrige uten indeksert tekst. Se Dokumentdekning.

Bruk norsk tallformatering. Ikke vis prosent for tomt eller ukjent inventar som om det var 100 % eller 0 %. Gjør hovedtall synlige uten horisontal rulling ved normal vindusstørrelse. Ikke tvangsmaksimer dialogen; viderefør felles vindus- og layoutprinsipper.

Flytt eksisterende SHA-256, revisjonsstier, SQLite-kontrollpunkt, kildebytes, komplekse XML-tellinger og full kjørehistorikk til en ekspanderbar «Tekniske detaljer» eller tilsvarende fane. Ingen teknisk informasjon fjernes fra ekspertvisning.

### 3.2.1 Målbilde – kompakt og fargekodet dialog (P1/P2)

![Målbilde for indeksstatus og klargjøring](../design-reference/noark5/prinsippskisser/24-indeksstatus-og-klargjoring-mal.png)

**Foreslått plassering av bildet:** `docs/design-reference/noark5/prinsippskisser/24-indeksstatus-og-klargjoring-mal.png`.

Målbildet er en statisk, original designskisse i DWM-stil med anonymiserte jobbtitler og tall fra eksemplet. Det viser ønsket layout og navigasjon, ikke en implementert skjerm. Nummer 24 er foreslått som neste skisse i eksisterende bildeserie. Eksakte dimensjoner og farger tilpasses appens felles komponenter.

**Problemer som skal løses:**

1. Statusene fremstår visuelt like selv om verifisering, begrenset dekning og feil har ulik betydning.
2. «Ferdig», «Leser historikk» og «Avsluttet» vises samtidig.
3. Teknisk råtekst dominerer venstre side mens høyre del av vinduet er lite utnyttet.
4. Dekningsfordelingen mangler visuell oppsummering.
5. Det er ikke tydelig nok hvordan en bruker kommer fra ekstraksjonsfeil til konkrete dokumenter.

**Layout fra topp til bunn:**

- Én samlet statuslinje: når kontrollen er ferdig, vis «Statuskontroll ferdig» og tidspunkt. Under reelt arbeid vis eksisterende fremdrift, arbeidssignal, tidsmåling og avbrudd. Når arbeidet ikke pågår, skjul aktive fremdriftsindikatorer eller vis dem i tekniske detaljer.
- Jobbtabell: behold A270/A280-avkrysning, fargekodet tekststatus og markert rad. Radvalg er inspeksjon, ikke valg for kjøring. Verifisert historikk skal skilles fra nyverifisert status. Farge og tekst skal være lesbare også ved valgt rad.
- To sideordnede paneler for valgt jobb: A270 viser objekter, verdier, XML-kilder og siste kjøring/verifisering; A280 viser tre nøkkeltall – behandlet, andel med indeksert tekst og gjenstående – samt uavhengige statusindikatorer for kjørefullføring og indeksverifisering.
- En proporsjonal, stablet horisontal stolpe viser A280-utfall etter inventar. Grønn = indeksert tekst, gul = ikke støttet, dempet oransje = beskyttet, grå = tomt tekstresultat, rød = ekstraksjonsfeil. Alle kategorier har tilhørende tekst, antall og prosent. En liten kategori kan være nesten usynlig i stolpen; derfor må tallene alltid vises separat. Bruk bare sammenlignbare, gjensidig utelukkende kategorier i stolpen; begrenset tekstuttrekk (+ eventuelle andre overlappende egenskaper) vises separat. Ved ukjent eller tomt inventar vis forklaring fremfor et falskt diagram. Dersom behandling pågår, skill gjenstående fra behandlingsutfall.
- Vis siste registrerte kjøring og sist verifisert status som ulike tidspunkt. Vis «Vis N ekstraksjonsfeil…» som kontekstavhengig inngang til dokumentdekning for markert jobb; ingen ny kjøring ved klikk.
- Sammenfoldbare områder for tekniske detaljer/kjørehistorikk og forhåndskontroll. Ved åpning av tekniske detaljer er alle tidligere opplysninger fortsatt tilgjengelige: SHA-256, indeksrevisjon, SQLite-kontrollpunkt, bytes, tegn, XML-kildestørrelser, policy, kvitteringer og historikk. Forklar også kildeomfang, f.eks. at arkivuttrekk.xml ikke inngår i den aktuelle metadataindeksen.
- Behold alle eksisterende hovedhandlinger, med tydelige tilstander: oppdater status, forhåndskontroll, start/fortsett, dokumentdekning, Innsyn, indekskvitteringer, diagnostikk, applogg, avbryt og lukk. Kjøringshandlinger krever eksplisitt valg og gjeldende sikkerhetskontroller. Ikke forhåndsvelg jobb eller indeks for ny behandling.

På smale vinduer kan A270/A280-panelene stables vertikalt med rulling i detaljområdet; hovedhandlinger skal være tilgjengelige uten at vinduet automatisk maksimeres. Målbildet viser en bred visning, ikke et minstekrav til vindusstørrelse. Samme informasjonsgrunnlag skal være tilgjengelig i Enkel og Avansert modus; ekspertbrukeren kan åpne detaljene direkte. Bruk eksisterende tema- og statusfarger, med tilstrekkelig kontrast – skissens farger er illustrerende.

### 3.3 Enhetlig norsk terminologi (P1)

| Intern nøkkel | Brukertekst |
|---|---|
| indexed | Med indeksert tekst |
| empty | Tomt tekstresultat |
| protected | Beskyttet |
| unsupported | Format ikke støttet |
| error | Fil-/ekstraksjonsfeil |
| limited | Begrenset tekstuttrekk |
| pending | Venter / gjenstående |

Behold interne verdier, dataformater og eksportkompatibilitet. Visningsoversettelser skal samordnes med eksisterende dokumentstatus og Innsyn. Kontroller om `limited` overlapper med `indexed` før kategorier summeres; ikke dobbelttell.

### 3.4 Dokumentdekning og nytt forsøk (P2)

Dagens løsning har allerede dokumentdekning og en eksisterende vei for nytt forsøk:

**Dokumentdekning → Åpne Innsyn for valgt jobb → Dokumentfulltekst → Dokumentstatus → Klargjør nytt forsøk…**

Forbedre inngangen til denne funksjonen, fremfor å etablere en parallell indeksmotor:

- Vis hvilke filer som har ekstraksjonsfeil, med eksisterende feilårsak og filreferanse.
- Gi en direkte inngang fra oppsummeringen til valgt jobbs dokumentdekning med feilfilter.
- Tilby tydelig klargjøring av valgte feilede filer gjennom eksisterende funksjon og kilde-/policykontroll.
- Forklar at «Fortsett dokumentindeksering» også kan behandle andre ventende oppføringer dersom slike finnes. Ikke lov et eksklusivt nytt forsøk hvis eksisterende motor ikke avgrenser slik.
- Behold tidligere utfall og historikk. Oppdater status etter utført arbeid.
- Ikke start indeksering automatisk ved åpning, statuskontroll eller dokumentdekning. Ny behandling krever brukerens valg.
- Beskyttede filer, tomme tekstresultater og ikke-støttede formater skal ikke automatisk omklassifiseres som ekstraksjonsfeil eller velges for nytt forsøk.

### 3.5 Historikk og ressursbruk (P1)

Skill tydelig mellom dato for siste indeksering og tidspunkt for nåværende verifisering. Når status bare er lest fra historikk, skal dette fremgå i hver relevant visning. Etter full verifisering skal statuslinjen ikke bli stående med «Leser historikk» eller generell kjøremelding hvis arbeidet er ferdig.

Behold eksisterende kontrollpunkter, avbrudd, forhåndskontroll og gjenopptakelse. Bevar tidligere indeksresultater og evidens. Statuskontroll skal ikke utløse ny dokumenttekstlesing eller omskriving av indeks. Unngå unødvendig ressursbruk og unødvendige vindushopp.

## 4. Implementering i eksisterende arkitektur

Aktuelle inngangspunkter identifisert i verifisert a32-commit:

| Komponent | Rolle |
|---|---|
| `gui_qt/insight_preparation_v027_a52.py` | Aktiv inngang til IndexBatchDialog, started-kobling |
| `app/index_observation_v030_a19.py` | Eksisterende lokal historisk observasjons-Store med identitet, binding og policy |
| `app/insight_search_v027_a54.py`, `gui_qt/insight_search_v027_a54.py` | Behovsstyrt søkegrunnlag, metadata kontra dokumentfulltekst |
| `app/index_status_v027_a55.py` | Verifisering, status og eksisterende A270/A280-observasjoner |
| `gui_qt/index_batch_v027_a54.py` | Hoveddialog, jobbutvalg, status, klargjøring og historikk |
| `gui_qt/index_projection_v027_a55.py` | Statuspresentasjon fra eksisterende observasjoner |
| `app/document_coverage_v030_a20.py` | Dokumentdekning og summering |
| `gui_qt/document_coverage_v030_a20.py` | Dokumentdekning for flere jobber |
| `gui_qt/document_index_v027_a53.py` | Dokumentstatus og eksisterende klargjøring av nytt forsøk |

Verifiser aktuelle filer mot gjeldende branch før implementering. Gjenbruk felles status-, logger-, vindus- og tabellkomponenter. Unngå å avlede maskinlesbar status fra ferdigformatert tekst; bruk strukturert statusgrunnlag der dette finnes. Bevar eventuelle eksisterende kontrakter og historiske statusmarkører.

## 5. QA og akseptansekriterier

- [ ] Eksemplet i punkt 2 viser 100 % behandlet, 97,89 % med indeksert tekst og nøyaktig tre ekstraksjonsfeil.
- [ ] Fullført indeks med feilregistreringer skilles fra avbrutt/feilet kjøring og skadet indeks.
- [ ] Begrenset dekning uten ekstraksjonsfeil er ikke en generell feilstatus.
- [ ] Historikk alene presenteres aldri som nyverifisering.
- [ ] Ukjent eller tomt inventar, delvis indeks, manglende grunnlag og policykonflikt gir korrekt status uten misvisende prosent.
- [ ] A270 er separat fra A280, og A270 fungerer uten A280 der grunnlaget tillater det.
- [ ] Alle utfall vises med norsk brukerterminologi og uten dobbelttelling.
- [ ] Dokumentdekning åpnes for riktig jobb og omfang, med tilgang til konkrete feil.
- [ ] Klargjøring av nytt forsøk krever eksplisitt valg og gjenbruker eksisterende kilde- og policykontroll; tidligere utfall beholdes.
- [ ] Tekniske detaljer, rapportbinding, kontrollpunkt, kvitteringer og logger er fortsatt tilgjengelige.
- [ ] Statuslesing alene endrer ikke indeks eller kildedata, og utløser ingen ny indeksering.
- [ ] Ingen endring i Noark 5-resultater, faglige vurderinger, sjekklistestatus eller godkjenningskriterier som følge av presentasjonsendringen.
- [ ] Dialogen fungerer ved laptop- og widescreen-størrelse, med begge moduser og gjeldende temaer.
- [ ] Ferdig status viser én konsistent melding uten aktive fremdriftsmeldinger; reell kjøring beholder eksisterende tids- og fremdriftsindikatorer.
- [ ] A270/A280-panelene utnytter skjermbredden uten å skjule nødvendige data på mindre skjermer.
- [ ] Dekningsstolpen er proporsjonal, bruker riktig nevner, og har lesbare tall og kategoriinformasjon også for svært små utfall.
- [ ] Markering av en rad endrer ikke avkrysning for etterarbeid; kontekstknappen for ekstraksjonsfeil åpner korrekt jobb uten å starte indeksering.
- [ ] Kjør relevante indeks-, dokumentdekning-, GUI- og regresjonstester samt full `test.bat` på Windows.

Aktuelle eksisterende testområder omfatter `test_v027_a53_document_index.py`, `test_v027_a55_index_integration.py`, `test_v030_a17_index_windows.py`, `test_v030_a31_index_status.py`, `test_v030_a32_index_activity.py` og `test_v030_a33_index_receipts.py`.

### 5.1 Funksjonell regresjon før grafisk redesign (P0)

| ID | Test | Forventet resultat |
| --- | --- | --- |
| T01 | Åpne med flere gamle jobber, tom/delvis observasjonscache | Historisk status normalt innen 1–2 s på testmaskin; instrumenter og bekreft ingen full indeks-/Source-hash, dyp SQLite-kontroll eller inventering. |
| T02 | Lukk/åpne og restart; annen klient | Lagret, riktig bundet historikk når tilgjengelig; ellers tydelig ukjent, ingen automatisk tung kontroll. |
| T03 | Oppdater status alle | Full kontroll og synlig reell fremdrift, korrekt kvittering etter vellykket fullføring. |
| T04 | Radvalg/avkryssing, ett manglende statusfelt | Bare riktig detalj/valg; ingen implisitt verifisering. |
| T05 | Innsyn, objekter eller metadata alene | Ingen dokumentplan/inventar; nødvendige integritetskontroller før faktisk metadatasøk. |
| T06 | Velg og bruk dokumentfulltekst | Nødvendig grunnlag klargjøres ved behov; manglende indeks merkes. |
| T07 | Avbryt/lukk status, Innsyn, preflight og fortsett | Kontrollert avbrudd, tilstand/verifisering ikke falsk fullført; siste vellykkede kvittering beholdes. Native Windows/Qt-livssyklus. |
| T08 | Endret, manglende eller korrupt indeks/policy | Ingen falsk nyverifisert status; eksplisitt kontroll avdekker avvik. |
| T09 | Konflikt i Work-identitet, annen klient/flytting | Ingen gjenbruk på tvers av jobber eller ubundet status; forklar årsak. |
| T10 | Eldre Work uten kvittering | Ukjent, tilbud om eksplisitt kontroll. |
| T11 | Før/etter, valgte A270/A280 og ingen valg | Uendret Source/ordinære kontrollresultater; ingen utilsiktet bygging. Preflight undersøker valgte operasjoner og nødvendige avhengigheter. |
| T12 | Enkel/Avansert, 4/5, Innsyn og statusdialog | Konsistent historisk/nyverifisert status, omfang, policy og tidspunkt. |

Praktisk test med flere tidligere fullførte uttrekk, inkludert stor indeks, store dokumentinventar, lokal/ekstern disk og SMB ved tilgjengelighet. Behold lokale øktdiagnostikker og kvitteringer uten å publisere interne casestier, skjermbilder eller arkivverdier. Mål åpning, omstart, radvalg og eksplisitt full kontroll separat. Ikke kjør A280 eller ordinære hovedkontroller for å teste passiv statusåpning. Kjør full test.bat og praktisk Windows-akseptanse; konklusjonen gjelder først når testresultatene foreligger.

## 6. Prioritering og innarbeiding i plan

1. **P0 / a33:** Rask passiv historikk, fjern automatisk full verifisering, eksakt identitet/kvitteringer, behovsstyrt Innsyn, avbrudd og tverrmodusstatus. Dette er første leveranse og releaseblokkerende indeksakseptanse.
2. **P1 / a33:** Samordnet statusmodell/presentasjon, lesbar hovedoppsummering, farger/diagram, terminologi, historikk og tekniske detaljer i tråd med målbilde 24. Gjenbruk eksisterende komponenter.
3. **P2 / a33 hvis trygt innen eksisterende funksjon:** Direkte filtrert navigasjon til dokumentdekning og eksisterende klargjøring for nytt forsøk. Ingen automatisk omkjøring eller ny motor. Ved uavklart funksjon avgrens eksplisitt med eier, ikke fjern tidligere krav.
4. Samordne med [GUI-TODO](GUI-TODO.md), [konsolidert backlog](DWM-BACKLOG-CONSOLIDATED.md) og [roadmap](../TODO-ROADMAP.md). Bruk [faglige statusfarger](../design-reference/noark5/prinsippskisser/20-faglige-statusfarger.webp) som referanse, men ikke bland faglig vurderingsstatus med teknisk indeksstatus.

QA-12 er planlagt a33, ikke implementert. Det andre klientnotatets krav og testmatrise er innarbeidet her med anonymiserte illustrasjoner og uten klientspesifikke identifikatorer; ingen konkurrerende plan. QA-07 er fortsatt sluttakseptanse og releaseport etter a33; tidligere QA-03/04/08/09 og øvrige akseptansekrav består. Ingen ny godkjenningsmodell, ny indeksmotor, normative kontroller eller releasebeslutning. A270/A280 er fortsatt valgfritt etterarbeid; P0 skal ikke gjøre frivillig fulltekstindeksering til krav for depotgodkjenning.
