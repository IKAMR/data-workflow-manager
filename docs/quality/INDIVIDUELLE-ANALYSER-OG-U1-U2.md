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
