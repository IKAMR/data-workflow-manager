# Individuelle analyser og historisk U1/U2-dekning

## Formål og arbeidsflate

Analyse og Resultatvisninger er komplementære. Fra Analyse kan brukeren åpne
«Individuelle analyser / U1/U2…», eller velge Noark 5-kontroller og åpne samme
visning med valgt nivå og omfang. Ingen eksisterende analyse, PUID-funksjon,
objektinspeksjon, KS-registrering eller rapportmotor erstattes.

Visningen har tre faner:

- Individuelle analyser: lagret målefelt, resultatverdi, tilgjengelighet,
  teknisk teststatus og kildehenvisning. Hele uttrekket eller én arkivdel.
- U1/U2-dekningskart: historisk katalogstatus ved siden av faktisk
  tilgjengelighet for eksplisitt kartlagte målefelt. Dette er ikke normativ
  kravdekning eller full uttrykksparitet.
- Avstemming: lagrede `_reconciliation`-resultater fra samme A130-kjøring.
  Disse gjelder hele uttrekket mot arkivdelene også når en arkivdel er valgt.
  Ingen nye summer eller normbrudd beregnes.

Nivå 1–8 ruter individuelle XML-analyser. Nivå 9 viser en separat lagret
Siegfried-dokumentindeks med A29-omfangsmarkør, rapportbinding og SHA-256.
Hvis indeksen ikke finnes, vises den som utilgjengelig. Bruk eksisterende
PUID-arbeidsflate for å bygge/åpne indeksen; denne visningen kjører ikke
Siegfried. Arkivdelvise dokumentfiler krever verifisert XML-kobling. Filer
uten entydig arkivdelkobling er ikke en del av et valgt arkivdelresultat.
Tverrgående kontroller er en egen inngang, ikke et nytt XML-nivå.

## Kilder og kartlegging

Maskinlesbar ruting: `config/noark5/analysis/individual_analysis_levels.json`.
Historisk grunnlag: `config/noark5/analysis/u1_u2_coverage_2026_05_26.json`.
Kartet beholder 42 historiske rådatapunkter, og ruter 58 individuelle
katalogtester (ikke U01/U02). En test kan ha flere relevante navigasjonsnivåer.
Nivåtilhørighet er ikke en påstand om normativ eierobjekt/kardinalitet.

Gjennomgått baseline: DWM `960fd143b29244740cfe25944cdd001e141b2d71`.
KDRS Query `a68d809ee04c8aceb75976c668bf9746e26d67cb`,
`doc/xml-queries_noark5_2026-05-26.txt` og tilsvarende `_U1.txt`/`_U2.txt`.
Noark 5-kilde: IKAMR/digital-archive-workflow
`8d28e312e1e38af8cb93bfe05cecef11e09af34f`,
`docs/kilder/noark/noark5/v3.1/schemas/arkivstruktur.xsd`,
`v4.0/schemas/arkivstruktur.xsd` og `v5.0/schemas/arkivstruktur.xsd` under
samme kilderot. KDRS er historisk testgrunnlag, ikke offisiell standard.
Gjennomgangen gjelder de aktuelle struktur- og statusuttrykkene, ikke en
full ny metadatakatalog-/kravrevisjon.

| Område | Historisk/teknisk begrensning som skal være synlig |
| --- | --- |
| Registrering uten dokumentbeskrivelse | Historisk kart viser C16/C16_R6; målet `registration_without_document_description` finnes i C19. C19 har ikke deklarert arkivdelmål. |
| Registrering per opprettelsesår | Historisk kart viser C16_01_R7 som gjelder journaldato; opprettetDato ligger i C16/C16_R6. |
| Mapper per nivå | C08s heluttrekksnivåer har ikke tilsvarende deklarerte arkivdelmålinger. Ikke bruk hele uttrekket som reserve. |
| Saksstatus | Historisk U1/U2 har `sakstatus`/`Underbehandling`; XSD bruker `saksstatus`. Ingen stille normalisering. |
| Journalstatus | Historisk U2s faste «Ekspedert»-uttrykk tester `Utgår`. Vis lagret observerte verdier separat. |
| Journaler og endringslogg | Separate kildefiler, ikke automatisk arkivdeltilordnet. |
| Dokumentobjekt/fil | XML-størrelse og antall dokumentobjekter er ikke fysisk dokumentfilstørrelse/-antall. |
| Noark-versjoner | Sakspart/part og graderinger beholdes i separate felt. Ingen automatisk versjonsslutning fra forekomster. |

Ingen historiske XPath-uttrykk, standardverdier eller beregningsmotor endres.
De eksplisitte målefeltgruppene er utvalgte referanser for gjennomgang, ikke
uttømmende dekomponering av alle U1/U2-uttrykk. Mangler i kartet må utredes og
avstemmes i videre utvikling; dette er ikke en påstand om at alle 42 punkter er
fullstendig dekket i en bestemt kjøring.

## Evidens og avgrensninger

Lesetjenesten i `app/individual_analysis_v027_a46.py` bruker den valgte
originale A250-depotrapportens `evidence.source_xpath_run`. Historiske
absolutte stier brukes ikke til å åpne filer; kun deklarert kjøringsmappe
bindes innen valgt Work. Jobb-ID, job_uid, registrert Source-identitet og
kjørings-ID verifiseres mot manifestene. A210s kanoniske referanser binder
masterindeks og individuelle JSON-filer med SHA-256; A230s kanoniske hash
kontrolleres når den aktuelle revisjonsmodellen er tilgjengelig. Manglende
binding avvises; ingen vilkårlig nyere kjøring brukes. Dette verifiserer
lagrede Work-filer, ikke dagens Source-XML. Lesingen er avbrytbar og utføres
utenfor GUI-tråden. Kontrollfiler leses med øvre grense 64 MiB og enkeltresultater
med øvre grense 32 MiB; større resultater vises som utilgjengelige i denne
første visningen. Full strømmende/sidevis visning av store målefelt gjenstår.

Arkivdeler velges med entydig systemID. `_archive_parts` og `archive_parts`
fra individuelle resultater behandles som arkivdelsamlinger; C02-identitet
kan hentes fra en entydig `archive_part_records`-post. Manglende, flertydige,
null- og tomme verdier har ikke samme betydning som en lagret numerisk 0.
Forhåndsvisning av store grupper er begrenset, og markeres eksplisitt. Ingen
nye faglige beslutninger eller vurderingsregistre opprettes. A46 er et
leselag for Analyse, ikke full integrasjon av alle nye målefelt i KS og rapport.

## Praktisk akseptanse

Bruk eksisterende ferdigkjørte jobber med A130/A210/A230/A250/A260.

1. Åpne Analyse og Individuelle analyser / U1/U2. Velg alle nivåer og et
   enkelt nivå. Kontroller at kilde og måleverdi vises ved radvalg.
2. Velg en arkivdel, deretter en annen. Kontroller C13 statusfordeling og
   C15 journalstatus mot lagrede individuelle JSON-filer. Null er ikke ukjent.
3. Kontroller U1/U2-dekningskartet og synlige gap i C19/arkivdel og C08/nivå.
4. Kontroller Avstemming, inkludert at omfanget alltid er hele uttrekket.
5. Åpne Noark 5-kontroller. Velg nivå og arkivdel; åpne a46-visningen og
   kontroller at omfanget følger med. Kontroller PUID-visning og lagret
   dokumentindeks som før. Prøv avbryt og lukking under innlasting.
6. Gjenta inngangen fra Enkel og Avansert modus og kontroller at ingen
   opprinnelige arbeidsflater eller KS-vurderinger forsvinner.

Regresjon: `tests/test_v027_a46_individual_analysis.py`; full `test.bat` og
praktisk Windows-/Qt-test før commit. Følg opp generiske verdifordelinger,
forekomstvisning, full strømming, KDRS-regresjonsparitet og faglig integrasjon i
senere inkrementer. Ikke merk utviklingspunktet ferdigtestet før akseptanse.

## Praktiske observasjoner etter a46-fix1 (2026-12-04)

Prøve på eksisterende JOB-003 i Enkel modus, hele uttrekket, uten ny
hovedkjøring. Individuelle analyser åpnes fra Analyse. Skjermbildene viser:

- 188 målefelt, 180 tilgjengelige; 42 tilgjengelige kartlagte U1/U2-punkter,
  ingen delvise/gap/utenfor kartlagt omfang i denne visningen.
- Separat lagret dokumentindeks: 3696 filer, 19 PUID-grupper.
- C19 finnes i Individuelle analyser ved søk `c19`. Lagret
  `registration_without_document_description` er 0, tilgjengelig, teknisk
  status `ok`. C19 har ingen egen avstemming eller deklarert arkivdelmåling.
  Ikke tolk fravær i Avstemming som manglende C19-test.
- De viste avstemmingsradene har Samsvar; dette bekrefter ikke alle rader,
  all U1/U2-uttrykksparitet eller normativ kravdekning.

Full Windows-test etter fix1, øvrige jobber og omfang er ikke dokumentert
bestått i denne dialogen. Før fix1 ga fulltesten 3 failures og 7 errors
fra samme kort-/langstiavvik i Windows Temp. Fix1 normaliserer Work-roten
og depotrapportens Work-prefiks før sammenligning, samtidig som kontroll
mot lenker/junctions og filer utenfor valgt Work beholdes. Fire nye
regresjonstester supplerer de opprinnelige 16. Ingen ny versjonsøkning.

Videre arbeid: faglig lesbar oversikt, norsk målefeltetikett, faktiske
verdier og fordelinger, synlig omfang og tydelig skille mellom tilgjengelighet,
teknisk status og faglig status. Bevar teknisk ID, rådata og kildehash som
etterprøvbare detaljer. Brukeren skal kunne bytte mellom detaljer under
resultattabellen og detaljer til høyre, med lagrede splitterforhold.
Se GUI-017/022/023 i [GUI-ToDo](../plans/GUI-TODO.md). Praktiske testlister
skal ha få konkrete handlinger med angitt fane og forventet resultat.


## Metadata og verdifordelinger (a47)

Fra Analyse åpnes **Metadata og verdifordelinger…**, eller fra Individuelle
analyser / U1/U2 og Noark 5-kontroller (XML-nivå 1–8). Velg nivå, hele uttrekket
eller entydig arkivdel og søk etter en egenskap. Egenskapstabellen viser
forekomster, unike eierobjekter med felt og eiere uten felt. Verdipanelet
viser eksakte observerte verdigrupper med antall forekomster og eiere.
Dobbeltklikk eller Vis forekomster åpner sidevise eieridentiteter og XML-linjer;
Vis eiere uten felt viser eierobjekter uten den aktuelle stien. Ingen ny
kontroll eller automatisk faglig vurdering. Fysiske dokumentfiler og PUID
beholder eksisterende nivå 9 i Noark 5-kontroller. Lagrede C19-verdier
og den nye observerte relasjonsfordelingen er forskjellige evidenstyper.

### Grunnlag og måleenheter

`app/metadata_distribution_v027_a47.py` bruker A37s utvidede strukturtagger
og foreldreregler, eksisterende eksakte Source-oppslag og a46s sikre Work-
filreferanser og normalisering av Windows Work-prefiks. A37s eksisterende
objektindeks beholder bare første direkte verdi per navn og begrenser
tekstlengder; den kan ikke brukes som en fullstendig verdifordeling.
Derfor strømmer a47 ved første eksplisitte åpning **arkivstruktur.xml** til en
supplerende, gjenoppbyggbar SQLite-leseindeks i Work:
`noark5_evidence/metadata_observations/`. Dette er ikke en ny master/testmotor
eller et parallelt vurderingsregister. Ingen eksisterende indeks, A130-, A140-,
A210-, A250-, KS- eller Source-fil endres. Cachemanifestet binder jobb-UID,
attesterte Source-byter, modellversjon og indeks-SHA; valgt original A250 og
jobbmanifest verifiseres ved åpning. Et verifisert grunnlag med samme
jobb-UID og Source-hash kan brukes uten å lese Source på nytt. Historisk
lagret grunnlag merkes, ikke påstått attestasjon av dagens Source.
Ny indeks krever at faktisk Source-hash samsvarer med fullført
`delivery_validation.source_sha256` i valgt A250. Manglende attest,
flertydig arkivdel, endret kilde, endret rapport under bygging eller korrupt
cache avvises; ingen fallback til en annen jobb eller bredere omfang.
Publisering skjer først etter full lesing og hashkontroll. Avbrutt bygging
publiserer ikke en delvis indeks. Store depotrapporter bruker etablert
A17-strømprojeksjon (avbrudd kontrolleres før/etter denne lesingen).

- Eier = strukturelt XML-objekt på valgt nivå. Arkivdel velges med entydig
  native systemID i både rapport og indeks. Arkivobjekter over arkivdelen
  arves ikke inn i arkivdelens eiertall. Ingen eierobjekter betyr ingen
  populasjon, ikke at alle metadata er kontrollert.
- Forekomst = én observert feltsti, attributt, understruktur eller direkte
  strukturrelasjon. En eier kan ha flere av samme verdi eller flere verdier.
  Summen av verdigruppenes unike eiere kan derfor overstige antall eiere.
- Observerte element-/attributtstier under nærmeste strukturelle eier
  er søkbare. Gjentatte underobjekter som avskrivning, korrespondansepart,
  part, skjerming og virksomhetsspesifikke metadata beholdes. Namespace
  inngår i feltidentiteten; ulike utvidelsesnamespace slås ikke sammen.
  Fremmede strukturtagger blir ikke nye Noark-eierobjekter.
- Utvalgte feltstier er også synlige når ingen forekomst er observert.
  Dette er en praktisk inngangsliste, **ikke** en versjonsspesifikk XSD-
  eller kravkatalog. «Eiere uten felt» teller alle eiere på valgt nivå uten
  den eksakte stien, ikke brudd på obligatorisk metadata. Ingen slutning
  om relevans for spesialiseringer eller underobjektkardinalitet.
- Tom tekst, bare blanktegn, xsi:nil oppgitt, understruktur, underobjekt
  og konkret tekstverdi skilles. XML-parserens tegnverdi brukes uten trimming
  eller semantisk normalisering (XMLs egen tegn-/linjesluttnormalisering
  gjelder). For komplekse elementer telles strukturen; blandet innhold
  i en container er ikke en komplett tekstfordeling. Oppgitt xsi:type
  beholdes leksikalsk, ikke oppløst til en normativ typeidentitet.
- Verdier grupperes eksakt i SQLite og hentes 100 om gangen. Lange
  tekster forkortes i GUI; gruppevalg bruker full lagret verdi via en
  scoped forekomstreferanse, ikke tekstforhåndsvisningen. Kolonneklikk
  sorterer synlig side; SQL gir stabil global sideorden. Første indeksering
  og store gruppeberegninger kan ta tid; avbrytbar bakgrunnslesing,
  SQLite på disk og ingen materialisering av alle verdier i Qt.
  Full ytelsestest på store faktiske uttrekk gjenstår.
- XML-linjer tilhører de attesterte kildebytene. Flere XML-elementer kan
  ha samme linjenummer. Intern eier-ID i a47 er ikke et løfte om samme
  ordinal som A37 når en fremmed/feilplassert strukturtagg forekommer.
  Full XML-kontekst, kildeeditor, standardverdier og faglige registreringer
  følger i a48–a50. Katalogen omfatter arkivstruktur.xml, ikke øvrige
  journal-/endringsloggfiler; disse beholdes i individuelle analyser.

Kildekontroll for a47: DWM `b0de246469c1b10f3764d8bb92d7eaa631ac0b52`.
De tre `arkivstruktur.xsd`-filene for v3.1/4.0/5.0 fra
`IKAMR/digital-archive-workflow` `8d28e312e1e38af8cb93bfe05cecef11e09af34f`,
og KDRS Standard/U1/U2 fra `IKAMR/KDRS_Query`
`a68d809ee04c8aceb75976c668bf9746e26d67cb` er kontrollert for aktuelle
status-/type-/relasjonsfelt. Filstier som i kildeavsnittet ovenfor.
Ingen normative eller historiske XPath-regler endres. M-ID, versjonsrelevans,
forventede verdier og full krav-/regresjonsparitet er ikke etablert av a47.

### Presentasjon og test

`gui_qt/panel_orientation_v027_a47.py` deles av Individuelle analyser og
Metadata og verdier. Detaljer under / til høyre, drabar splitter,
separate forhold per orientering/arbeidsflate og Standardoppsett lagres i
lokale Qt-innstillinger, aldri i originaldata. Individuelle analyser får
norske etiketter for prioriterte målefelt (ukjente beholdes), lagret verdi
først og egen knapp Tekniske detaljer for kilde-ID, SHA og rå forhåndsvisning.
Fullstendig norsk målefeltregister, felles detaljviser og øvrig GUI-ToDo
følger senere. Separat vindusgeometri for Enkel/Avansert er fortsatt åpen.

Regresjon: `tests/test_v027_a47_metadata_distribution.py`.
Fulltest a46 etter fix1 er nå dokumentert i pushet `docs/test-results/v0.2.7-a46.md`
(5439 tester, 5396 bestått, 43 hoppet over, ingen feil). A47: bruker rapporterte full `test.bat` OK før fix1. Ved første åpning av
Metadata og verdier forsvant visningen etter indeksering. Fix1 benytter native
Qt-sortering med typede celleverdier og helt avsluttet spørringstråd før
neste spørring; ny `tests/test_v027_a47_metadata_gui.py`. Praktisk åpning
og gjennomgang etter fix1 fungerer ifølge bruker. Selve krasjårsaken er
ikke bekreftet; full Windows-testlogg etter fix1 er ikke gjennomgått her.

### Praktisk a47-verifikasjon (2026-12-04)

Observerte resultater i brukerens skjermbilder fra Enkel modus, Metadata og
verdier, nivå 6 Registrering/journalpost:

| Jobb / omfang | Egenskap | Observerte tall |
| --- | --- | --- |
| JOB-003 / hele uttrekket | Metadataoversikt | 11 694 objekter i indeksen, 2 077 registreringer, 64 egenskaper |
| JOB-003 / hele uttrekket | Journalstatus | 2 077 forekomster hos 2 077 eiere, ingen eiere uten felt. Fire grupper: 2 028 + 35 + 9 + 5 = 2 077. |
| JOB-003 / STHA3 | Journalstatus | 671 forekomster hos 671 eiere, alle i gruppen Arkivert |
| JOB-003 / STHA3 | Avskrivningsmåte | 146 forekomster hos 144 eiere; 527 av 671 eiere uten felt. Fem grupper: 134 + 6 + 3 + 2 + 1 = 146. |
| JOB-002 / Strandafjellet KF 3 | Journalstatus | 150 forekomster hos 150 eiere, alle i gruppen Arkivert. 2 895 objekter i hele indeksen. |

Avskrivning viser hvorfor forekomst og eier må holdes adskilt. Eiere uten
felt er ikke automatisk et avvik. Bytte mellom Detaljer under og Detaljer
til høyre er praktisk vist. Testingen er avsluttet av bruker. Disse
observasjonene dokumenterer viste verdier og omfang, ikke uavhengig
reberegning fra original XML eller full normativ dekning. JOB-001, full
forekomstneddrilling, vedvarende orientering etter omstart og storfiltest
er ikke dokumentert med konkrete skjermbilder i denne gjennomgangen.

### Videre faglig presentasjon og navigasjon

M-ID skal være egen, smal kolonne i egenskapstabellen, med verifisert
Noark 5-versjon og metadata-/objektkontekst. Ukjente eller flertydige
referanser markeres uten å skjule feltet eller konstruere M-ID. Den
generelle referansemodellen skal kunne utvides med katalog, versjon,
metadataidentifikator og objekt-/feltsti for andre datasett (Noark 4,
SIARD og andre metadatakataloger), uten å tvinge alle til M-ID-format.
Dette er planlagt a49, ikke ferdige adaptere. Analyse-navigasjonen bør
samordnes fra a48; lesbar detaljvisning og kildeinnsyn følger a48, faglige
vurderinger a50. Se [GUI-ToDo](../plans/GUI-TODO.md) GUI-024–026.

## Videreføring i a48

Felles [detaljviser og forekomstinnsyn](../gui/XML-JSON-OG-FOREKOMSTINNSYN.md)
bruker deklarerte kildehash og åpner originaltekst/struktur uten ny kontroll.
Dette løser tilgang til kildefilen, ikke a46s målefeltmaterialisering over
32 MiB. A47s metadataforekomster kan navigeres på tvers av sider og åpnes
på dokumentert XML-linje. M-ID og faglige vurderinger følger a49/a50.


## Metadatareferanser og katalogoppslag

Fra a49 viser Metadata og verdier en egen M-ID-kolonne først i tabellen,
med søk på identifikator eller feltnavn. Oppslaget bruker versjonen fra
lagret A250 og eksakt XML-namespace, eiernivå og relativ elementsti.
Spesialiserte XSD-typer brukes som mulige deklarasjonskontekster, ikke som
bevis for at alle eierobjekter har den spesialiseringen. Manglende eller
flertydige koblinger skal ikke skjule de observerte feltene. At et felt
har 0 forekomster er ikke i seg selv en normativ vurdering.

`config/noark5/standards/noark5_xsd_metadata_reference.json` er en avledet
leseprojeksjon fra `IKAMR/digital-archive-workflow`, commit
`8d28e312e1e38af8cb93bfe05cecef11e09af34f`, og de seks konkrete
`metadatakatalog.xsd`- og `arkivstruktur.xsd`-filene under versjonsmappene
v3.1, v4.0 og v5.0. Eksakte stier og Git-blob-SHA står i datafilen.
Dataprojeksjonen inneholder navngitte M-merkede typer, deres basetyper og
utvalgte direkte XSD-fasetter, og lokale elementdeklarasjoner i navngitte
strukturtyper. Den er sammenlignet mot de seks kildefilene, ikke en ny
XSD-valideringsmotor. Hver versjon er et selvstendig datasett.

| Versjon | M-merkede XSD-typer | Strukturtyper | Unike kartlagte eiernivå/feltstier |
| --- | ---: | ---: | ---: |
| 3.1 | 158 | 29 | 315 |
| 4.0 | 158 | 29 | 315 |
| 5.0 | 159 | 29 | 336 |

Katalog / krav åpner et separat referanseoppslag, med M-ID, XSD-type,
basetype, strukturstier, kildefil og versjonsidentitet. Andre versjoner
kan undersøkes uten å endre valgt jobb eller tilskrive dem jobbens lagrede
teststatus. Den eksisterende metadata-, standardverdi-, avleverings- og
kravregistreringen leses som egne kilder. Listen skiller eksplisitt
registrerte standardverdikontroller fra kandidater funnet ved feltnavn i
XPath-katalogen. Lagret A250-status vises bare når den er entydig og den
konkrete depotrapporten fortsatt har SHA-256 som metadataindeksens binding.
En katalogkobling eller en gjennomført test er ikke normativ kravdekning.
Kravfanen viser de eksisterende registrerte kravene, deres dokumenterte
status og kilde. Fravær av registrerte krav betyr ikke fravær av krav i
standarden.

Standardliste og avleveringsliste sammenlignes separat med den observerte,
uforandrede verdien. Forkortede verdier sammenlignes ikke. Forskjell mellom
XSD-enumerasjoner og eksisterende standardverdiliste flagges i detaljene
som QA-behov uten å endre kontrollregler. Eksempelvis er M300 i XSD 3.1/4.0
og det registrerte standardverdigrunnlaget ikke nødvendigvis likt. XSD 5.0
har også erstattet flere tidligere enumerasjoner med tekstbegrensninger.
Lokalt minOccurs/maxOccurs er ikke samlet kardinalitet gjennom foreldre,
valg, underobjekter eller spesialiseringer. Ingen nye normbrudd, faglige
vurderinger eller godkjenninger utledes av oppslaget.

`app/metadata_reference_v027_a49.py` har en generell referanseidentitet
med profil, versjon, identifikator, eier, feltsti, namespace og kilde.
Adaptere for Noark 4, SIARD og andre datasett er ikke implementert.
Originale Noark-dokumenter utover de seks XSD-filene kunne ikke leses som
binærfiler via tilkoblingen under denne leveransen. Eksisterende delvise
normative registre gjenbrukes uten utvidelse eller ny normativ attestasjon.
KDRS Standard/U1/U2 ble gjennomgått i kildecommit
`a68d809ee04c8aceb75976c668bf9746e26d67cb`; de eksisterende testdefinisjonene
og historiske uttrykkene endres ikke. Full krav- og metadatakatalogrevisjon,
alle kontrollkoblinger, XSD-validering av faktisk uttrekk og faglige
beslutninger er fortsatt separate oppgaver.

Praktisk test: JOB-003, nivå 6, søk M053, og kontroller at tidligere
verdifordeling og arkivdelomfang er uendret. Velg katalogoppslag og se 5.0,
3.1 og 4.0 som adskilte referanser. Ved M619 må eier-/forekomsttall og
feltnavn fortsatt være uendret. Test av GUI og hele Windows-suiten gjenstår.

## Faglige registreringer på observerte metadata og objekter

Metadata og verdier har fra a50 faglige vurderinger for en hel observert
verdigruppe, alle eiere uten valgt felt i valgt omfang eller ett konkret
eierobjekt. Kolonnen Faglig status viser siste direkte registrering;
💬 n viser direkte registreringer og ↳ 💬 n viser dokumentert relasjon til
andre registreringer. Relatert betyr ikke at objektet har arvet en faglig
status. Manglende felt er en observasjon, ikke automatisk et avvik.

`app/observed_assessments_v027_a50.py` bruker eksisterende
`depot_annotations.json` med et additivt `assessment`-felt. Målet bindes til
jobb, rapport, XML, indeks, omfang og eksakt gruppe eller objekt. Hele
verdien brukes i medlemskap, også når GUI forkorter den. Gruppevurdering
lagres én gang, ikke én kopi per forekomst. Original XML og indeks
kontrolleres på nytt før eksplisitt lagring med eksisterende brukeridentitet.
Tidligere og ikke lenger verifiserbare registreringer vises separat i
historikken; de gir ikke aktiv status eller bobletelling.

DAKM-oppslag gjenbruker valgt M-ID og Noark-versjon når de er dokumentert.
Fritekst krever ikke konfigurert DAKM. Standardtekst og kildeproveniens
lagres med den menneskelige vurderingen. Ingen ny Noark-regel innføres.

KS-fremdrift teller direkte vurderte funn i den verifiserte A12-indeksen.
Krever avklaring er en delmengde av vurderte funn; grupperegistreringer
telles ikke som direkte KS-funnvurderinger. Aktiv fase og neste handling
vises uten tvungen rekkefølge. Eksisterende KS-lagring og faglig innstilling
beholdes.

Avgrensning: A50s bobler gjelder det nye observerte vurderingsgrunnlaget i
Metadata og verdier. Eksisterende A4/A31/A37- og PUID-vurderinger beholdes
med sine identiteter; de er ikke automatisk koblet til A50-eieridentitet.
A31s samlingsvurderinger gjelder fortsatt avviksforekomster og PUID.
A50s hele verdigruppers medlemskap gjenverifiseres mot indeksen; eksplisitte
delmengder er ikke innført her. Eldre rapportlesere kan lese merknadens
etikett og tekst, men strukturert projeksjon av `assessment`, fullstendig
felles historikk og rapportvalg med verifisert medlemskap gjenstår.
Praktisk Windows-/Qt-test og ytelse med mange vurderinger gjenstår.


## Samlet faglig status og mottakerrapport (a51)

A51 utvider den etablerte A32/A33-katalogen fra den virkelige Qt-integrasjonen
(`gui_qt/report_workflow_v027_a51.py`) med
`noark5_workflow/reporting/observed_assessment_projection_v027_a51.py`.
Ingen nye kontrollresultater eller registre skrives. Den originale A32-
katalogen, rapportvalget, HTML/CSV/JSONL, revisjonskontrollen og atomiske
publiseringen beholdes. For headless bruk av de eksisterende A32/A33-API-ene
må `install_projection()` aktiveres eksplisitt; dette er ikke en endring av
CLI-syntaks eller samtlige eldre rapportveier.

- A50-gruppe, manglende felt og eierobjekt gjenverifiseres mot eksakt lagret
  metadataindeks og dens manifest, jobb og valgt A250-rapport. Ingen ny lesing
  av original XML eller ny teknisk test. Indekser kan brukes uten montert
  Source dersom lagret grunnlag er intakt.
- Forekomst- og eierantall, avgrensning, DAKM-proveniens, siste registrering
  for samme mål og historiske vurderinger vises separat. Uverifisert eller
  endret grunnlag gir sperret historikk, ikke null medlemmer eller godkjenning.
  Arkivdelkobling krever entydig ID og verifisert medlemskap. Hele uttrekkets
  grupperegistrering kan vises som relatert i en arkivdel; ikke som vedtak.
- Samlet faglig status viser registreringer, ikke summert samlingsmedlemskap
  eller nye direkte KS-vurderte funn. Tidligere A4/A31/A37-registre beholdes.
- Rapportutkast har tydeligere valg av mottaker og arbeidsrekkefølge: velg
  faglig innhold per mottaker, begrunn eventuell innstilling, forhåndsvis
  og generer. Endrede valg fjerner utdatert forhåndsvisning; ny eksport
  kontrollerer revisjonen. Ingen tvungen rekkefølge eller automatisk lagring.
- `ks-delingsoversikt.json` og `depot-delingsoversikt.json` er lokale
  inventar over eksisterende mottakerspesifikke rapportfiler med byteantall
  og SHA-256. De inngår i A32s publiserte evidensmanifest. Den komplette
  lokale pakken er fortsatt intern og kan inneholde begge mottakernes
  faglige merknader. En delingsoversikt er ikke en sanitert leveranse: kontroller
  innhold, autorisasjon og eventuelle interne lenker før utlevering.
  Bevaringsutvalg og endelig vedtak gjøres eksplisitt i etablerte prosesser.

Avgrensning: ikke full tverrvisningsparitet eller automatisk godkjennings-/
bevaringsbeslutning, ingen ny arkivstandard. A51s GUI-adapter og full A32/A33
rapportintegrasjon må retestes i komplett repo; lokal test har ikke native
Qt eller alle gamle moduler. Ytelse, store eksportpakker og distribuerte
Work-kopier gjenstår.
