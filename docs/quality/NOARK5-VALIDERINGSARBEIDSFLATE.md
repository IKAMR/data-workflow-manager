# Faglig valideringsarbeidsflate

## Formål og versjonsstatus

Første implementasjon fra v0.3.0-a1, med v0.2.8 (`cc482aa7f95c53034763e25d041bc46885fb2479`) som baseline. [Valideringsstrategien](../plans/NOARK5-VALIDERINGSSTRATEGI.md) beskriver hele målbildet; denne filen beskriver faktisk innfasing og varige tekniske kontrakter. Det opprettes ingen ny normativ regel, kontrollmotor, rapportmotor eller lagret faglig statuskode.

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
