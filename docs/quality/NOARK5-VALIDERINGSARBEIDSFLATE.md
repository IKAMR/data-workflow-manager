# Faglig valideringsarbeidsflate

## Formål og versjonsstatus

Første implementasjon fra v0.3.0-a1, med v0.2.8 (`cc482aa7f95c53034763e25d041bc46885fb2479`) som baseline. [Valideringsstrategien](../plans/NOARK5-VALIDERINGSSTRATEGI.md) beskriver hele målbildet; denne filen beskriver faktisk innfasing og varige tekniske kontrakter. Tabellen nedenfor beskriver a1 som historisk utgangspunkt; avsnittet om videreføring beskriver gjeldende a2. Det opprettes ingen ny normativ regel, kontrollmotor, rapportmotor eller lagret faglig statuskode.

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
- Metadata og Vurderinger får egne underfaner. Metadata åpner fortsatt den etablerte A47/A50-dialogen med eksakt nivå og arkivdel. Vurderinger er samlet eksisterende status for valgt omfang, ikke et nytt nivåspesifikt register. Full innebygd metadata- og vurderingsredigering er senere arbeid. Forrige/Neste og alle eksisterende innganger beholdes.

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
