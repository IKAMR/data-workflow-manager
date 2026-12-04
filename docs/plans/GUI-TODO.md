# DWM – løpende GUI-ToDo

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

## Åpne punkter og retest

| ID | Prioritet | Observasjon / ønsket forbedring | Status og grunnlag |
| --- | --- | --- | --- |
| GUI-001 | H | Enkel modus starter på steg 3 «Kontroller / kjør» ved åpning av ferdig jobb. Åpne normalt steg 4 «Oversikt»; bevar riktig steg for ny, ufullstendig, klar, pågående eller avbrutt jobb. Respekter senere manuell navigasjon. | Åpen, a44, 2026-12-03; kildeverifisert eldre startregel. Faglig plan a45. |
| GUI-002 | H | Uklare og overlappende navn «Avvik / KS / godkjenning…», «Se kontrollresultater…», «Analyse…», «Kvalitetssikring / rapport…». Standardiser fire innganger i begge modi: Analyse, Resultatvisninger, Kvalitetssikring, Kjøredetaljer. Resultatvisninger beholdes permanent; ikke bruk «Legacy» eller navn som signaliserer avvikling. Følg navneforslag i punkt 2.5 i faglig hoveddokument, med korrekt ruting og verktøytips. | Åpen, a44, 2026-12-03; kildeverifisert ulike innganger. Faglig plan a45, oppdatert beslutning 2026-12-04. |
| GUI-003 | M | Avansert modus: venstre jobb-/arbeidsflytpanel var for smalt ved åpning på stor skjerm. Rimelig automatisk bredde uten å overstyre manuelt flyttet splitter; mindre skjermer skal fortsatt fungere. | Kontroller, observert a36; a37 forbedret automatisk panelbredde. |
| GUI-004 | M | Etter «Eget vindu» og «Fest til hovedvindu» for Kjøreløp/Kjørelogg: fordel ledig plass fornuftig; unngå unødvendig manuelt draging og bevar eksplisitte størrelser. | Kontroller, a36-observasjon; retest a44 før ny endring. |
| GUI-005 | M | Setup: flere faner/innstillinger gjorde vinduet for smalt. Startbredde må passe innhold, DPI og skjerm; husk manuell størrelse og tillat rulling på små skjermer. | Kontroller, a36-observasjon 2026-12-03; a37 utvidet Setup. |
| GUI-006 | M | Tilleggsdeljobb må vise riktig ID, f.eks. A140, ikke «[A???] A140 Tilleggsdeljobb». Historikkrad skal ikke bli kjørbar. | Kontroller, a36-observasjon; a37 rettet visnings-ID ifølge kode/endringslogg. |
| GUI-007 | M | Under ekstra A140/A210–A260-kjøring: vis aktiv jobb, aktiv deljobb og reell total-/deljobbfremdrift. Historisk 100 % for hovedkjøring er ikke pågående etterkontrolls fremdrift. Unngå «Workflow fullført» som eneste status under aktiv etterkontroll. | Kontroller, a36-observasjon; a38–a44 har status-/tidsforbedringer, verifiser faktisk live fremdrift ved en senere nødvendig etterkontroll. Ingen ny kjøring bare for kosmetisk sjekk. |
| GUI-008 | L | Tid: bruk lokal visning med korrekt tidssone (inkl. sommer/vintertid). Behold UTC i lagrede logger og marker ukjent historisk tidssone. | Kontroller, tidligere én times avvik; a38 korrigerte visning av lagrede kjøringer. |
| GUI-009 | L | Norske knapper og grammatikk: «Close» -> «Lukk», entall/flertall i etterjobbtekst, konsistente norske etiketter. | Kontroller, a36; a37 Dokumentavstemming har norsk Lukk. Se etter andre forekomster, ikke endre rå logg-/statuskoder. |
| GUI-010 | M | Analyse/Noark 5-kontroller: søk skal gi synlig respons og resultatantall; tydelig hva som søkes (egenskap, objekt, verdi, PUID) og valgt omfang. Enter, automatisk søk og tømming må være konsistente. | Kontroller, a36–a37; søk er utvidet. Full verdifordeling og forekomstvisning er faglige punkter, ikke kosmetikk. |
| GUI-011 | M | PUID-/objekt-/merknadstabeller: sorterbare tall/tekst, lesbare kolonner, MIN/MAX, merk/fjern alle, tydelig utvalg, nok plass til innhold på mindre skjermer. | Kontroller eksisterende a8/a9/a29/a37-støtte i a44 før ny GUI-endring. |
| GUI-012 | L | Små/store skjermer: dialoger på riktig skjerm, lagre vindusposisjon, sikre synlige knapper, tydelige splittere og kontrast i lys/mørk modus. Ikke tving størrelsen etter manuell endring. | Kontroller ved løpende GUI-test; tidligere layout- og a42-presentasjonsforbedringer må bevares. |
| GUI-013 | M | Gjennomgå lange eller overlappende vindus-/knappenavn i Analyse, Resultatvisninger og KS. Foreslåtte navn nederst i Analyse: Arkivstruktur, Noark 5-nivåer, Standardtekster. Bruk korte funksjonsnavn og jobb/omfang i tittelen; for eksempel Faglig status, Sammenlign uttrekk og Funnvurdering. Bruk Faglige vurderinger som overordnet begrep, Samlingsvurdering, Vurder objekt og Med / uten faglig registrering; Merknad beholdes som én type. Ikke endre lagrede koder. Bevar alle fire hovedinnganger og spesialfunksjoner. Bruk verktøytips til utfyllende beskrivelse. | Åpen, a44, 2026-12-04; terminologiforslag i faglig hoveddokument punkt 2.5. |
| GUI-014 | H | Standardiser bobleindikator og egen kolonne Faglig status i relevante tabeller på tvers av nivå 1–9, Arkivstruktur, Analyse, Resultatvisninger og KS. Gjenbruk a4-boblen (`💬 n`, `↳ 💬 n`); vis direkte og relaterte registreringer separat, korrekt antall og utilgjengelig grunnlag. Åpne vurderingshistorikk med klikk/tastatur, behold tilgang til ny vurdering uten boble og bruk tydelig tekst i tillegg til ikon/farge. | Åpen, a44, 2026-12-04; eksisterende a4-boble verifisert i kode. GUI-visning er ToDo, datakontrakt og utvidet faglig dekning følger hoveddokument punkt 6.4–6.5 og a45/a48/a50. |
| GUI-015 | H | Standardiser detaljnavigasjon i alle relevante jobb-, kjøre-, Analyse-, Resultatvisninger- og KS-flater: dobbeltklikk/Enter/synlig Detaljer-handling, kontekstmeny og tilbakeflyt. Prioriter jobb, planlagt deljobb og faktisk kjøring med eksakt logg/resultat. Ingen kjøring eller lagring via radaktivering. | Åpen, a44, 2026-12-04; se [detaljnavigasjon og innsyn](../gui/DETALJNAVIGASJON-OG-INNSYN.md), NAV-01–54. |

## Avsluttede punkter

Ingen punkter registrert som praktisk verifisert i denne listen ennå.
Flytt først hit etter test av relevant gjeldende versjon, med referanse.

## Nye funn

Legg til neste ledige `GUI-016` osv. i tabellen. Bruk for eksempel:

`GUI-nnn | prioritet | arbeidsflate: faktisk -> ønsket | Åpen, dato, versjon`
