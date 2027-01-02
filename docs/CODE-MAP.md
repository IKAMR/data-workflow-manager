# Code map og samspill mellom kilder

## v0.3.3-a3 – direkte mappeimport og avgrenset DWM-evidens

- `dias_plan.py`: import_roots/import_paths gjenbruker add_folder og
  PackagePlan._insert; uendret identisk valgt fil gjenbrukes, kollisjon
  avviser hele operasjonen. Rekursiv import med tomme mapper, AIC/IP-
  og UUID-TAR-sperre, eksplisitt rolle i SIP-utkast v1 (bakoverlesbar).
- `gui_qt/dias_package_v033_a1.py`: tre mapper med uavhengige kildevalg,
  lokal fil-URL drop i samme tre, valgt mål, utvid/sammenfold, SIARD-rolle,
  SWM referanse/organisert og DWM-historikk; native Qt min/max. Samme
  pakkemotor og ekstern kontroll. `dialog_ownership_v032_a21.py` og
  `window_layout_v030_a17.py`: kall Qt QWidget.window direkte.
- `noark5_workflow/operations/dias_evidence.py`: avgrenset lesing av
  eksisterende mottakssnapshot, status/ID og manifest fra transfer;
  kandidat/stats, ingen ny ledger eller PREMIS. `app/ingest_operation_log.py`
  og `app/verified_transfer_v030_a25.py` er fortsatt produsenter.
- `tests/test_v033_a3_dias_import.py`: syntetisk import/pakke/evidens,
  bakoverlesing og Qt-regresjon (avhengig av PySide6).

## v0.3.3-a2 – felles virtuell pakkeplan

- `noark5_workflow/operations/dias_plan.py`: PackagePlan/Entry, eksplisitte
  kilde-/målfiler og mapper, atomisk modellendring, stat-snapshot,
  utkast v1, SWM-forslag og SIARD-periodelesing.
- `dias_package.py`: plan.freeze leverer samme inventar til a1-motor;
  gamle folder-/extra_files API uendret. `dias_epp.py`:
  inspect_external_package med avgrensede varsler; validate_epp_package
  er streng produksjonskontroll.
- `gui_qt/dias_package_v033_a1.py`: felles Qt-dialog, lazy tre, eksplisitt
  Work-/SWM-valg, utkast, ekstern kontroll og arbeidstråd.
  `reporting_preservation_v020_a4.py` delegerer ny/fra jobb.
- `tests/test_v033_a2_dias_plan.py`: syntetiske plan-/pakke-/integritet-
  og Qt-regresjoner, ingen privat testpakke i repo.
- Kanonisk profil: `docs/integrations/dias/EPP-SIP-AIC.md`; loggkontrakt
  `docs/LOGGING-PROVENANCE.md` og generisk event store.

## v0.3.3-a1 – EPP SIP/AIC

- `noark5_workflow/operations/dias_package.py`: eksisterende registrert
  Noark 5-operasjon og eksplisitt `create_standalone_package` deler
  samme inventar-, staging-, TAR- og publiseringsmotor.
- `noark5_workflow/operations/dias_epp.py`: ett felles METS-headerkart,
  ET-profil, PREMIS 2.0, EPP-logg, lokalt XSD-oppslag og
  `validate_epp_package` (ikke ingest). `dias_schemas/` er hash-pinnede
  originalskjemaer; inkludert via package-data, binær Git-bytebehandling.
- `gui_qt/reporting_preservation_v020_a4.py`: egen pakkehandling før
  aktiv-jobb-sperre. `gui_qt/dias_package_v033_a1.py` pakker eksplisitte
  mapper i QThread, frosset lokal brukeridentitet, avbrudd og resultat.
- `dias_mets.py` og 47-felt Work-editor beholdes; importerer relevant
  projeksjon. `tests/test_v033_a1_dias_epp.py` konstruerer sitt eget
  datasett; ingen reelle uttrekksdata i repo.
- Teknisk kontrakt: `docs/integrations/dias/EPP-SIP-AIC.md`.

## v0.3.2-a35 – parallelle arbeidsvinduer og kontekstanalyse

- gui_qt/parallel_review_v032_a35.py: selvstendig steg 6 med jobbinding,
  geometri, livsløp, selectorreservasjon og oppfrisking; periodeinnsyn
  gjenbruker AnnualCounts/PeriodMatrix (A16). Faktiske innganger via
  validation_workspace_v030_a1 og extraction_home_v031_a5.
- gui_qt/window_layout_v030_a17.py og dialog_ownership_v032_a21.py:
  eierkjede, ikke fremmed modalgren. index_windows_v030_a17:
  eksisterende mutasjonsvern med separat steg 6-reservasjon.
- app/detail_viewer_v027_a48.py: midlertidig SQLite-projeksjon av
  attestert XML, behold eksakt XML-verdi og paginert tre.
  app/xml_insight_v032_a35.py: kombinert søk, A49 XSD M-ID, nodeposisjon
  og lesbar kontekst. GUI XmlSearch i A48, ingen ny permanent indeks.
- app/finding_context_v032_a35.py: eksakt QA-indeksmedlemskap, XML-eier
  og registrerte roller, grupper med separate antall; A13 låst
  batch writer for eksplisitt delgruppe. gui_qt/finding_context_v032_a35:
  undersøk og åpne eksisterende A48 med samme midlertidige lesemodell;
  professional_review_v031_a6.review_values er felles KS-editor.
- Tester: tests/test_v032_a35_xml_context.py; A48, A47/A49, A34, A32/A33,
  steg 5 og periode-/rapporttester beholdes.

## v0.3.2-a34 – kontekstnavigasjon og stabil fremdrift

- app/context_navigation_v032_a34.py: semantiske hovedtallsruter,
  gruppering av lagrede standardverdisammenligninger, eksakt
  versjonsreferanse og konservative katalog-/XSD-stiforslag.
- gui_qt/professional_review_v031_a6.py → A8/A37 objekter og A46
  fil/PUID; app/noark_object_browser_v027_a5.py: eksakt eierlinjefilter.
  gui_qt/workshop_v027_a37.py beholder opprinnelig scope og filter.
- gui_qt/finding_navigation_v032_a32.py → A47/A49/A50 felt, standard,
  forekomster og eksisterende vurderingsregistre. A47-forekomst åpner
  A8/A37 med samme XML-attest. A8 bruker A48 XML og A52 verifisert kopi.
- app/noark5_format_overview_v027_a7.py og GUI A7/A9/A46: eksplisitt
  all-PUID-lesevisning med sidevis indekssøk, ingen automatisk kopiering.
- gui_qt/stable_file_line_v032_a34.py og A53: fast filnavnlinje.
  gui_qt/window_layout_v030_a17.py: polert, breddeavhengig layoutminimum
  før native geometri. test_v032_a34_context_navigation.py.

## v0.3.2-a33 – separate tekstkorreksjoner

- app/review_text_corrections_v032_a33.py: individuell og samlet eksakt
  forhåndsvisning/lagring, samme A13 writer-lock, uendret medlemskap og
  tekstversjon. noark5_workflow/reporting/qa_text_corrections_v032_a33.py:
  separat, atomisk korreksjonshendelse per handling, signert SHA-256,
  verifisert binding til original hendelse, før/etter og redaktør.
  A13 og A12 readers projiserer gjeldende tekst, A13-faglig ledger uendret.
  Rapportens eksisterende review-revision omfatter den projiserte teksten.
- noark5_workflow/analysis/depot_text_corrections_v032_a33.py:
  vurderingsbundne korreksjoner med separat før/etter-logg og felles
  OS-frigjort skrivelås. Depotets current er verifisert projeksjon av
  original history; ny vurdering bevarer loggen. app/depot_review_v019_a2.py
  og depot_assessment.py bruker denne også for arkivdeler.
  professional_report_v027_a32.py verifiserer projeksjonen før rapportvalg.
- gui_qt/professional_review_v031_a6.py og depot_review_v019_a2.py:
  separate eksplisitte handlinger, lesbar teksthistorikk, status/valg
  uendret ved tekstkorreksjon. combined_review_v031_a16.py: behold
  frikoblet editor, samme kilde- og kladdsperre for begge handlinger.
- tests/test_v032_a33_text_corrections.py: atomisk gruppe, originalhistorikk,
  redaktør, utdatert tekst, manipulert logg, rapport og depot/arkivdel.

## v0.3.2-a32 – ekte funninnsyn og samlet revisjon

- gui_qt/combined_review_v031_a16.py: selvstendig depoteditor fra 5/7;
  nøkler for åpent vindu, kladd og tilbakekalling. window_layout_v030_a17.py:
  eiermodal dialogpolicy. app/depot_review_v019_a2.py og
  noark5_workflow/analysis/depot_assessment.py: gjeldende beslutningssperre.
- app/review_group_revision_v032_a32.py / qa_paged_review_v023_a12.py:
  aktuelle gruppehendelser, eksakt medlemskap og eksisterende writer-lock,
  historikkført revisjon. professional_review_v031_a6.py (app/GUI):
  gruppevis redigering, valg og radaktivering.
- app/finding_navigation_v032_a32.py: verifiser eksakt KS-kildepost,
  dekomponer lagrede standardverdi- og Arkade-kontroller.
  gui_qt/finding_navigation_v032_a32.py: ruter til A19/A48 XML,
  A47/A49 egenskaper/katalog, A8 eksakt objekt og A46 PUID/test.
  A47 støtter eksakt rapportert verdi, A8/A37 eksakt system-ID.
- tests/test_v032_a32_finding_navigation.py: gruppehistorikk, endret
  medlemskap, aggregater, kildeverifikasjon, kladdsperre og Qt-modalitet.

## v0.3.2-a31 – hovedvurdering og responsiv status

- `analysis/depot_assessment.py` (under noark5_workflow) beholder
  reason, legger til valgfri ingress i samme historikk, validerer og
  materialiserer. `app/depot_review_v019_a2.record_depot_review` og
  `gui_qt/depot_review_v019_a2.DepotDecisionDialog` gjenbruker samme
  lagring og laster gjeldende eksakt vurdering inn i editoren.
- `professional_report_v027_a32._depot_rows` tar med ingress, og
  `report_assessment_text_v032_a31` projiserer allerede valgte rader til
  publiseringsvalg; aldri endre katalogen. `report_context_v031_a25`
  og `report_front_v032_a25` plasserer valgt tekst. A23-prosessen
  fryser effektive valg og avtrykk, gjenbruker HTML/PDF/DOCX/ODT.
- `gui_qt/combined_review_v031_a16` direkte heluttrekksstatus,
  tema snarvei, tilpass paneler. `professional_status_v027_a33`
  og `assessment_status_v031_a24` beholder eksakt scope, viser
  ikke-aktuelt for unassigned. `window_layout_v030_a17.fit_table`
  har opt-in responsive med manuelle drag, også i ReportSelectionDialog.
- `tests/test_v032_a31_main_assessment.py`: syntetisk historikk,
  utelatelse, katalogfrys, scope, HTML/PDF/Word, Qt-regresjoner.

## v0.3.2-a30 – fast bunnfelt i faglig gjennomgang

- `gui_qt/window_layout_v030_a17.py:open_guided_geometry`: behold den
  eksisterende eier-/skjermgeometrien; review-rollen (trinn 6) får ikke
  en ytre QScrollArea, selv ved trang normal åpningsstørrelse.
- `gui_qt/professional_review_v031_a6.py:GuidedReview`: samme arbeidsflate,
  styring og nivåmeny. Fast topp/bunn, høyre faner bruker lokal
  `review_surface_layout_v032_a30.review_page` som scroll-reserve.
- `ReviewFooterLayout` gjenbruker
  `annual_controls_v031_a30.AnnualControlLayout` og wrapped_rects; ingen
  rekonstruksjon av knapper og ingen faglogikk. Måler faktisk kontrollbredde,
  bryter rader og høyrejusterer synlig navigasjon.
- Regresjon: `tests/test_v032_a30_review_surface.py`; behold
  `tests/test_v031_a29_guided_geometry.py` og
  `tests/test_v031_a30_annual_chart.py`. Native akseptanse åpen.

## v0.3.2-a29 – brevfelter og sluttkontroll

- `app/report_letter_v032_a29.py`: validering, datoformat, avtrykk
  og kontroll av frosne per-rapport-felt.
- `app/report_context_v032_a21.py`: entydig avtale og pakkenummer fra Work.
- `gui_qt/report_process_v030_a23.py`: brevfelt vises bare ved brevmal.
- `noark5_workflow/reporting/report_front_v032_a25.py`: kort brevforside
  med vurdering, omfang og faktiske A–D. Samme dokumentmotor og vedlegg.
- `tests/test_v032_a29_report_acceptance.py`: syntetisk felt-/format-/
  manifestkontroll, ikke private testdata.


## v0.3.2-a28 – eksplisitt leveransekontekst

- `app/report_delivery_relations_v032_a28.py`: validering av roller,
  kildehenvisninger og relasjoner, Work-binding, atomisk lagring og
  manifestavtrykk, feltverdier og HTML-seksjoner.
- `gui_qt/report_delivery_relations_v032_a28.py`: modal editor fra
  eksisterende rapportprosess; eksplisitt lagring og separat rapportvalg.
- `report_process_v030_a23.py`: avleder/validerer valgt lagret kontekst
  før staging; frys i manifest, kontroller ved publisering. Eksisterende
  a27-grupper R08/R09/R10 og a26-felt brukes, ingen ny eksportmotor.
- `tests/test_v032_a28_delivery_relations.py`: validering, Work-revisjon,
  konflikter, valgt/utelatt kontekst, HTML/PDF/DOCX, felt og uaktuell eksport.

## v0.3.2-a27 – profilbundet kapittelrekkefølge og brevmal

- `app/report_layout_v032_a27.py`: ni kapittelgrupper, tillatte maler,
  referanser til eksakte tekstrevisjoner og kontroll mot frosset manifest.
  `app/report_profiles_v032_a12.py`: valgfri layout i eksisterende variant;
  `app/reusable_profiles_v032_a11.py`: kompatibelt valgfritt fullt variantfelt
  i eksisterende egen rapportprofil.
- `gui_qt/report_builder_v032_a12.py` og `gui_qt/report_process_v030_a23.py`
  bruker samme `gui_qt/report_layout_v032_a27.py` for kapittelrekkefølge,
  eksakte ressursbindinger og mal. Gjenbruk tekstregisterdialog til valg.
  Vis/avklar manglende revisjon før rapportbygging, ingen ny profiltype.
- `noark5_workflow/reporting/report_layout_v032_a27.py` flytter hele
  genererte kapitler og grupperer valgt tekst fra a25/a26, før
  nummerering/TOC og samme dokumenteksport. `report_front_v032_a25.py`
  har faste sammendrags-/brevforsider. `report_process_v030_a23.py`
  binder og verifiserer layout, tekstvalg, mal og profil.
- `tests/test_v032_a27_report_layout.py`: portabilitet, manglende/avvikende
  revisjon, eldre standardvariant, actual HTML/PDF/DOCX, tekstutelatelse,
  frosset layout og valgfri native Qt-test.

## v0.3.2-a26 – feltutfylling og regelstyrt tekst

- `app/report_text_resources_v032_a25.py`: utvid samme immutable
  ressursformat med valgfri deklarativ regel; eldre revisjonsbytes uendret.
- `app/report_text_resolution_v032_a26.py`: feltkilde, kontekst,
  eksakt regelutfall, enkeltpass utfylling, beslutningsavtrykk,
  kilde-/rapportbinding, minimal utelatelse og manifestverifikasjon.
- `gui_qt/report_text_resources_v032_a25.py`: samme editor med
  felt og regelvalg. `gui_qt/report_text_resolution_v032_a26.py`:
  individuell gjennomgang, redigering, bekreftelse og utelatelse.
- `gui_qt/report_process_v030_a23.py` og tilsvarende backend:
  frys rapport-ID/-tid og effektive parametre før bekreftelse;
  backend avleder på nytt, avviser avvik før staging, eksporter via
  eksisterende motor og integritetskontroll. `report_front_v032_a25.py`
  gjengir kun faktisk valgte tekster med revisjon og bekreftelsesstatus.
- `tests/test_v032_a26_text_resolution.py`: felt, regler, manglende
  verdier, revisjon, uaktuell bekreftelse, minimal utelatelse,
  faktisk HTML/PDF/DOCX og verifikasjon av manifest.

## v0.3.2-a25 – versjonert rapporttekst og sammendragsforside

- `app/reusable_profiles_v032_a11.py`: samme portable konvolutt og
  validatorregister, ny kind report-text. Eksisterende report/system/depot
  endres ikke i format eller betydning.
- `app/report_text_resources_v032_a25.py`: immutable ID/revisjon,
  språk, eier, kategori, R-modul, statisk tekst og deklarerte felter;
  validation/import/eksport/frosset snapshot. Bruker eksisterende
  sikker per-bruker datarot og ikke-overskrivende filpublisering.
- `gui_qt/report_text_resources_v032_a25.py`: administrer og velg eksakte
  tekstrevisjoner; `gui_qt/report_process_v030_a23.py`: standardomfang,
  valgfri LEGO-visning og kort forsidemodus, sender valgte tekster
  til eksisterende backend.
- `report_front_v032_a25.py`: kort forside og bokstavelig tekstblokk
  fra frosne ressurser; samme faglige vurdering/tekniske status.
  `report_process_v030_a23.py`: frys og verifiser ressursmanifest;
  `report_documents_v032_a4.py`: sideskift i Word (PDF støtter dette fra før).
- `tests/test_v032_a25_text_resources.py`: revisjonsbevaring,
  konflikt/portabilitet, feltvalidering, uendrede standardprofiler,
  verifisert første PDF-side, Word-sideskift og frosne tekstvalg.

## v0.3.2-a24 – rapportmoduler og vedleggsplassering

- `app/report_profiles_v032_a12.py`, `report_composition_v032_a8.py`:
  behold aktiv LEGO-profil, hoved-/detaljmoduler og ingress. R01–R22
  er en kartlegging, ikke nye aktive profil-ID-er.
- `report_context_v031_a25.py`: A–D, omfang, arkivdeler, årsvolum og
  perioder; felles kilde for vedleggsnavn.
- `report_annex_layout_v032_a24.py`: én projeksjon fra faktisk generert
  A–D og effektive E-/formatvalg, visningsnavn og plassering.
- `report_documents_v032_a4.py` og `report_package_a16.py`: les
  frosne sider, PDF/Word med integrerte vedlegg og liggende sider;
  ODT konverteres fra samme redigerbare innhold.
- `report_process_v030_a23.py`: HTML-notis og manifestets
  `report_annex_layout`, verifisert ved klargjøring/publisering.
  `gui_qt/report_process_v030_a23.py`: lesbare filvalg, eksakt sti som data.
- `tests/test_v032_a24_annex_layout.py`: les faktiske PDF-sider og
  bokmerker, Word-overskrifter, selektive vedlegg, manifest og HTML.
- Se R01–R22 og videre ressurs-/tekst-/relasjonsplan i
  [REPORT-OUTPUT](reporting/REPORT-OUTPUT.md).

## v0.3.2-a23 – rapportopprydding

- `noark5_workflow/reporting/report_cleanup_v032_a23.py`: avgrenset
  opprydding, journal og bakgrunnsretry av eksakt forlatt privat mappe.
- `report_odt_v032_a8.py`: separat Writer-profil, komplett stabil ODT,
  behold data og reell konverteringsfeil uavhengig av opprydding.
- `report_process_v030_a23.py` (backend og Qt): verifisert pakke
  publiseres atomisk, separat status for utsatt opprydding.
- `gui_qt/__main__.py`: lokal oppstartsretry etter profilport.
- `tests/test_v032_a23_report_cleanup.py`: simulerte Windows-låser,
  journal/omstart, identitet, ODT og byteidentisk publisering.

## v0.3.2-a22 – obligatorisk desktopidentitet

- `app/user_profile.py`: eksisterende lokal profil og uendret
  bruker-ID, `registration_complete`, verifiserende registreringsport,
  delvis organisasjonsprofil kan kompletteres; gjenbruk atomisk JSON-lagring.
- `gui_qt/startup_user_profile_v032_a22.py`: bruker den samme
  `ReviewUserProfileDialog` som Setup, med oppstartsvariant og
  avbruddssemantikk; ingen ny profildatabase.
- `gui_qt/__main__.py`: etter migrering og før API/hovedvindu/jobbliste,
  også safe mode. `app/identity_provider.py` og `UserIdentity` beholdes.
- `tests/test_v032_a22_startup_registration.py`: første start, avbrudd,
  omstart, gammel/delvis profil, korrupte data, lagringsfeil, per-bruker
  rot og kobling til den aktive Qt-oppstarten.
- Senere flerbruker: utvid eksisterende IdentityProvider/transportnøytral
  identitet i samme GUI/CLI/API → jobb/workflow/executor-arkitektur.
  Se USER-04–07 i konsolidert backlog.

## v0.3.2-a21 – metadata og eierrelativ dialogpolicy

- `app/report_context_v032_a21.py`: leser kun eksisterende
  `metadata/depot_metadata.json`, jobbidentitet, rolleprioritet, SHA-256,
  depotavstemming, systemprofilkart og kanonisk rapportmål.
- `app/user_profile.py`, `gui_qt/depot_review_v019_a2.py`,
  `gui_qt/start_shell_v020_a1.py`: samme lokale brukerprofil utvidet med
  organisasjon og kortnavn, tilgjengelig i Setup og rapportdialog.
- `gui_qt/report_process_v030_a23.py`: prefill, synlig kilde-/depotkontroll,
  brukerprofil, systemregisterimport og uttrykkelig kobling på jobb.
  `noark5_workflow/reporting/report_process_v030_a23.py`: sikker opprettelse
  av standard rapportforelder og kontroll av metadatarevisjon ved eksport.
- `gui_qt/dialog_ownership_v032_a21.py`, `gui_qt/__main__.py`:
  felles Qt-filter for modale dialoger, integrert ved oppstart;
  `window_layout_v030_a17.py`: separate størrelsesroller.
- `gui_qt/combined_review_v031_a16.py`: infopanel med orientering og
  splitterpreferanse i eksisterende detaljfane.
- `tests/test_v032_a21_report_context.py`: syntetiske metadata-, profil-,
  mål-, register-, revisjons- og geometriregresjoner samt Qt-røykprøve.

## v0.3.2-a20 – én innholdsbasert rapport

- `app/report_profiles_v032_a12.py`: faglig variantnøkkel,
  kompatibilitet med a11/a12, eksplisitt konfliktløsing og effektiv
  LEGO-presentasjon.
- `noark5_workflow/reporting/report_process_v030_a23.py`: ny faglig
  standardflyt, aktørfelt, preflight per format og eksisterende
  frosset publisering. `professional_report_v027_a32.py`,
  `qa_complete_report_v023_a13.py` og A51-projeksjonen bygger ett
  rapportgrunnlag, ett register og valgte tillegg.
- `report_top_v032_a12.py`, `report_context_v031_a25.py`,
  `report_documents_v032_a4.py`, `report_presentation_v032_a7.py`
  og `report_odt_v032_a8.py`: innhold, kontekst og sammensetning
  for HTML og valgte dokumentformater.
- `gui_qt/report_process_v030_a23.py`,
  `gui_qt/report_builder_v032_a12.py` og depotprofileditoren:
  én variantbane, synlige formater, eksplisitte LEGO-valg.
- Vurderingseditorer og faglig arbeidsflate bruker ett inkluderingvalg;
  eksisterende lagrede flagg er kompatible. Ingen automatisk migrering.
- `tests/test_v032_a20_content_reports.py`: reell syntetisk
  rapportgenerering, profil/formatmatrise, kompatibilitet,
  dokumentinnhold, lenker, manifest og publisering.

## v0.3.2-a19 – lokal stasjonspreferanse

- `app/joblist_drive_preferences_v032_a19.py`: per-listesti atomisk
  JSON-preferanse, referansesignatur fra sorterte Work-UID-er og stier,
  matcher kun ved eksakt samme verifiserte mapping, glem-valg.
- `app/joblist_drive_detection_v032_a14.py`: eksisterende oppdagelse
  kjøres før og etter samtykke, også ved husket valg; endret signatur
  eller mapping avbryter. Boolsk samtykke-API fortsatt støttet.
- `gui_qt/job_portability_v030_a14.py`: tre valg og lokal sletting,
  samme preflight via `application_api.open_job_list` som tidligere.
- `tests/test_v032_a19_joblist_drive_preferences.py`: syntetiske
  disker og lokale midlertidige preferanser; ingen reelle data.

## v0.3.2-a18 – visuell Work-resultatstatus

- `app/work_access_status_v032_a18.py`: ren presentasjonsklassifisering
  av audit, historiske rader, baseline og faktisk reparasjonsutfall.
  Grønn krever komplett positiv ordinær kontroll og ingen uavklarte rader.
- `gui_qt/work_access_visual_v032_a18.py`: semantisk resultatbanner og
  fargepalett, tekst/ikon sammen med farge. Tabellmodellen i
  `work_access_table_v032_a16.py` beholder eksakt radbinding.
- `gui_qt/work_access_v032_a14.py`: viser før/etter i samme økt,
  videresender faktisk reparasjonsresultat, skiller plan og lesekontroll.
- `gui_qt/window_layout_v030_a17.py`: tidligere r02 `exec_owned`/
  `owned_position` lagt inn igjen; opt-in modal, ikke endring i uavhengig geometri.
- `tests/test_v032_a18_work_access_status.py` og
  `tests/test_v032_a17_owned_dialog.py`: visuell status og plassering.

## v0.3.2-a17 – Work-tilgang, observasjoner og plan

- `app/work_access_review_v032_a17.py`: felles lesende presentasjonsmodell
  for ordinær avvikshistorikk i dialogøkten, planstatus, strukturerte
  sperrer og begrenset lokal UAC-visningskontekst.
- `app/work_access_v032_a14.py`: Plan.blockers med sperret scope og
  konkret feilobjekt; eksisterende entries/errors/candidates
  beholdes; ingen reparasjon når errors foreligger.
- `app/work_access_v032_a15.py`: audit(track=...) registrerer bare
  faktisk lesbare tidligere stier med kompatibel objekttype.
  UAC-snapshot er visningsdata, ikke reparasjonsmål.
- `gui_qt/work_access_v032_a14.py` og `work_access_table_v032_a16.py`:
  behold ordinær tabell, separat plan, femte planstatuskolonne,
  ny ordinær kontroll; `app/work_access_elevated_v032_a15.py` viser
  snapshot og forhøyet plan separat.
- `tests/test_v032_a17_work_access_review.py`: fire avvik/to sperrer,
  individuelt omfang, historikk og positive lesetester, delvis kontroll,
  UAC-kontekst og native Qt-planvisning.

## v0.3.2-a16 – GUI for Work-tilgang

- `gui_qt/work_access_table_v032_a16.py`: felles visningsrader for audit
  og plan, QAbstractTableModel/QSortFilterProxyModel; eksakt radvalg via
  mapToSource, ikke tabellens visningsindeks. Per-bruker QSettings for
  kolonnebredder, tilbakestill og full verdi i verktøytips.
- `gui_qt/work_access_v032_a14.py`: samme eksisterende dialoginngang,
  tydelige lesende/undersøkende handlinger og separat bekreftelse;
  gjenbruk `window_layout_v030_a17.fit_window`.
- `app/work_access_v032_a15.py`: ukjent objekttype ved mislykket stat,
  ikke oppdiktet filtype. ACL- og UAC-operasjoner ellers uendret.
- `tests/test_v032_a16_work_access_gui.py`: syntetiske fire avvik,
  sperrer, ukjent type og native Qt sortering/valg.

## v0.3.2-a15 – Work-tilgang

- `app/work_access_v032_a15.py`: avgrenset/full lesende inventering,
  Win32-probe og feilklassifisering, utvalgt filplan og målmappeprobe,
  samt avgrenset ShellExecuteExW/runas-oppstart.
- `app/work_access_v032_a14.py`: frosset ACL-plan og samme DACL-/SHA-256-
  journal for kjent sett eller eksplisitt utvalgt fil; beholdt a14 API.
- `gui_qt/work_access_auto_v032_a15.py`: kø og lesende arbeider uten
  automatisk eskalering; `app/application_api.py` og
  `app/work_persistence_v018_a10.py`: varsel ved åpning, gjenhenting
  og ny Work-registrering. `gui_qt/job_portability_v030_a14.py` installerer
  samme inngang og norsk stasjonsbekreftelse.
- `gui_qt/work_access_v032_a14.py`: full kontroll, valg, ny kontroll
  og reparasjon, UAC ved aktuell tilgangsfeil. `app/work_access_elevated_v032_a15.py`:
  separat stdlib/Tk-dialog under Windows UAC, ikke forhøyet hovedapp.
- `gui_qt/report_process_v030_a23.py`: lesende preflight i eksisterende
  rapportarbeider. `tests/test_v032_a15_work_access.py`: deterministiske
  feil, egen filplan, rapportpreflight, native Win32-prober.

## v0.3.2-a14 – gjenbruk av flyttet Work

- `app/joblist_drive_detection_v032_a14.py`: UID-/stioppslag, foretrekker
  verifisert stasjonen til åpnet jobbliste. Ingen Windows-alias; opptatt
  gammel bokstav hindrer ikke bruk av ny.
- `gui_qt/main_window.py`, `gui_qt/job_portability_v030_a14.py`,
  `app/application_api.py`, `noark5_workflow/core/job_store.py`: bekreftelse
  og runtime-Work-referanser før vanlig jobbinnlasting.
- `noark5_workflow/core/portable_work_v032_a14.py`, `work_job_store.py`:
  jobblokasjon, aktuelle stier, opprinnelige definisjonsstier og brukte
  stasjonsbokstaver ved normal lagring. Ingen automatisk Source-/evidensskriving.
- `app/ks_xml_evidence_v023_a19.py`, `noark5_document_workbench_v027_a6.py`,
  `document_index_v027_a29.py`, `noark_object_browser_v027_a5.py`,
  `individual_analysis_v027_a46.py`, `siegfried_binding_v027_a35.py`,
  `core/artifact_identity.py`, `operations/canonical_siegfried_selector_v027_a30.py`:
  bruk lokasjonsoppslag uten å fjerne øvrige hash-/UID-kontroller.
- `core/publication_stage_v032_a14.py`: unik Windows-staging, benyttes i
  A260 og avleveringsvalidering. Eksisterende publiseringskontrakter beholdes.
- `app/work_access_v032_a14.py`: avgrenset Work ACL-plan, DACL-diagnose
  med PowerShell, eksplisitt reset til forelderarv med icacls, backup og
  byteverifisering; `gui_qt/work_access_v032_a14.py` er dialog/arbeider fra
  eksisterende jobbmeny. `tests/test_v032_a14_work_access.py` dekker
  syntetiske sperrer, sikkerhetskopi, arv, innholdsbevaring og native NTFS.
- `tests/test_v032_a14_joblist_drive_detection.py`: portabilitet, nye og opptatte
  stasjonsbokstaver, avbryt, UID, historiske stier, staging og native integrasjon.

## v0.3.2-a13 – felles datarot

- `app/user_data_v032_a13.py`: kanonisk rot, kildekatalog, transaksjon,
  SHA-256, sikkerhetskopi, konfliktregler og gjenopptak.
- `app/user_profile.py:user_data_dir`: eksisterende felles inngang for
  depot-/rapportprofil, logo, volumregister og fysiske overføringer.
- `settings.py:config_path` / `app/settings_portable.py`: samme konfigurasjon
  ved vanlig lagring, eksport/import og reset.
- `app/run_request_audit_v018_a9.py`, `app/tool_health_v024_a5.py`,
  `app/noark_experience_v0114_a7.py`, `metadata_templates.py`,
  `report_recovery_a203.py`: eksisterende registre, kun ny felles sti.
- `gui_qt/user_data_v032_a13.py`, `gui_qt/__main__.py`: migrer eksisterende
  QSettings-namespaces før widgets; INI under rotens qt; navngitte systemprofiler.
- `gui_qt/setup_v018_a7.py` / `setup_v0110_a2.py`: åpne datamappe i aktiv Setup.
- `tests/test_v032_a13_user_data.py`, `tests/run_tests.py`: isolert migreringstest
  og testrot. Se [lagringskontrakt](storage/USER-DATA.md).

## v0.3.2-a12 – depot-eide rapportbyggeklosser

- `app/depot_profiles_v022_a1.py`: samme depotprofilregister,
  versjonert profilrevisjon, to normaliserte logoressurser og rapportvarianter.
- `app/report_profiles_v032_a12.py`: låst standard, scope/variant,
  validering, portable depotkonvolutter, migrering og profilavtrykk.
- `gui_qt/depot_profile_v022_a1.py` og `gui_qt/report_builder_v032_a12.py`:
  profilforvaltning, logoeksempel og ordnede ingressmoduler.
- `gui_qt/report_process_v030_a23.py`: bruke depotvariant og jobbvalg;
  uendret prepare/verify/publish-kjede for faktisk forhåndsvisning.
- `report_top_v032_a12.py`, `report_context_v031_a25.py` og
  `report_documents_v032_a4.py`: ingress fra mottakerfiltrert projeksjon,
  uavhengige vedlegg, kompakt logo og valg av E.
- `tests/test_v032_a12_depot_profiles.py`: profil/komposisjon på syntetiske data.

## v0.3.2-a11 – profiler og direkte eksport

- `app/reusable_profiles_v032_a11.py`: felles typet profilkonvolutt,
  eksplisitte validatorer, atomisk JSON-skriving, lokale rapportprofiler
  via eksisterende `app/user_profile.py:user_data_dir`. Standarder bygges
  fra de aktive MODULES/DETAIL_MODULES, ikke en parallell rapportmotor.
- `gui_qt/report_process_v030_a23.py`: velg, bruk, lagre som, gjør til
  standard per mottakertype, importer/eksporter/slett; gjenbruk eksisterende
  QSettings-systemprofilregister og søk, uten ny duplikatdatabase.
- `report_composition_v032_a8.py` / Core `report_process_v030_a23.py`:
  samme normalisering av logo fra fil og innebygde profilbytes.
  Direkte eksport går gjennom eksisterende prepare/verify/publish.
- `tests/test_v032_a11_report_profiles.py`: profilkontrakt, overføring,
  kollisjon, logo, KS/depot/intern og native dialog (når Qt finnes).

## v0.3.2-a10 – faglige registreringer og rapportlesing

- `app/extraction_review_v031_a36.py`: lesende projeksjon av eksisterende
  verifisert A12-indeks og gjeldende A13-hendelser; ingen ny datakilde eller
  indeksbygging. Gruppert med A13 `group_report_key` og samme G-referanse
  som rapportmotoren. `app/extraction_home_v031_a5.py` og
  `gui_qt/extraction_home_v031_a5.py`: gjenbruk eid lesearbeider, scope og
  spesialistdialog; direkte, avgrenset gruppedetalj.
- `report_presentation_v032_a7.py` og `report_documents_v032_a4.py`:
  HTML-kapittelliste etter konklusjon, dokumentreferanse før trykk-TOC.
  `report_process_v030_a23.py` (Core/Qt): manglende metadata, norsk eksplisitt
  bekreftelse; samme frosne eksport, profil og logo.
- Regresjon: `test_v032_a10_report_overview.py` med syntetiske poster;
  viderefør a36 og a5–a9 rapportmatriser. Windows native akseptanse åpen.

- a8: Valgfri redigerbar LibreOffice Writer-rapport (.odt) for KS/depot/intern pakke, identiske moduler og frosset filmanifest. Krever lokal LibreOffice Writer; ingen ny Python-avhengighet.

## v0.3.2-a8 – RAP-28–46

- GUI: `gui_qt/report_process_v030_a23.py` – gjenbruk FrozenReportDialog,
  lokal profilindeks i QSettings, depotlogo, modulvalg og kompakt preview.
- `report_composition_v032_a8.py` – logo-raster, profiltreff, modulkatalog,
  strømmende mottakerrestpunktprojeksjon (begrenset eksakt XML-samsvar).
- `report_process_v030_a23.py` – frys, manifest, mottakersett, rapportidentitet.
- `qa_complete_report_v023_a13.py`, `report_context_v031_a25.py` og
  `report_presentation_v032_a7.py` – stabile funnankere, G-referanser,
  hovedvurdering, arkivdelvolum og mottakertilpasset innhold.
- `report_package_a16.py`, `report_documents_v032_a4.py`,
  `report_word_chart_v032_a6.py` – logo, sideflyt, bunntekst og dokumentlenker.
- `app/professional_review_v031_a6.py` – eksisterende A12/A13 samlevurdering,
  lesende restpunktshjelp; ingen ny vurderingsledger.
- Regresjon: `test_v032_a8_report_composition.py`, a7 kombinasjonsmatrise,
  a1 temasamordning og A13/A23/A32/A51.

## v0.3.2-a7 – RAP-13–27

- A32 export_professional_reports, A23 prepare_report og
  _refresh_guides/_verify_final_package: gjenbruk av A51-delingsoversikt,
  endelig inventar etter all rendering, eksakt allowlist og manifest.
- report_presentation_v032_a7: HTML-anker, formatlenker og intern startsidestruktur;
  ingen ny rapportmotor.
- report_context_v031_a25: separat faglig hovedtelling, formatstatus og
  måling/kilde/omfang; samme verifiserte a6-statistikk.
- report_documents_v032_a4, report_package_a16: stående/liggende
  sideoppsett, tabellflyt og rapport-ID; legacy PDF-bane beholdes.
- A23 Qt: gjenbruksprofil og lokal historikk, valgt faginnhold, formatknapper
  og kvittering; depot_review_v019_a2: samme rådgivende statusregel som A32.
- Regresjon test_v032_a7_report_integrity og eksisterende A13/A23/A32/A51/a6.

## v0.3.2-a6 – RAP-01–12

- `report_statistics_v032_a6.collect`: gjenbruk av eksakt A210-inventar og
  valgt PRONOM-evidens; ingen ny skanning.
- `report_context_v031_a25`: separat inventar, full formatoversikt, periodekilder,
  samlet vedleggsnav og arkivdelidentitet.
- `report_layout_v032_a6`: delte kolonnevekter, G-referanser til fellesmerknad.
- `report_word_chart_v032_a6`: native OOXML-diagram med innebygget arbeidsbok.
- `report_documents_v032_a4`, `report_package_a16`: PDF/Word TOC og layout;
  kompakt E. A13 råregister beholdt.
- `report_process_v030_a23` (core/Qt): rapport-ID/revisjon, eksplisitt lokal
  gjenbruk av systembeskrivelse. Test `test_v032_a6_report_quality`.

## v0.3.2-a5 – mottakeravgrenset fagrapport

- `report_context_v031_a25.write_depot_context`: samme kildeverifiserte
  kontekst og A–D-vedlegg for KS og depot; hovedbeslutning først.
- `professional_report_v027_a32` og `qa_complete_report_v023_a13`:
  én valgt hovedbegrunnelse, kildetall per pulje, partnavn, INFO/NOTE,
  mulig statuskonflikt uten endring av vedtak.
- `report_process_v030_a23` (core/Qt): rapportidentitet, systembeskrivelse
  og valgfritt PDF-vedlegg E; frosne mottakerfiler og manifest.
- `report_documents_v032_a4`, `report_package_a16._pdf_bytes`: gjenbruk av
  PDF-renderer, lxml for aktive mottakerrapporter, bokmerker/TOC,
  tabellhoder og Word-felt; legacy-renderer beholdt.
- `professional_review_themes_v032_a1.connections`: eksplisitt samsvar
  på fil/linjenivå som supplement, ingen ny objektidentitet eller arv.
- Regresjon `test_v032_a5_recipient_reports`; eldre A13/A23/A32/a4-tester.

## v0.3.2-a4 – faglig flyt og rapport

- `app/professional_review_themes_v032_a1.py`, `app/professional_review_v031_a6.py`:
  avgrenset kildesamordning, filter, gruppekommentar og bekreftet restbehandling.
- `qa_paged_review_v023_a12.py`, `qa_review_v021_a13.py`: append-only kobling til
  tidligere gruppe ved identisk vurdering, uten å overskrive historikk.
- `gui_qt/professional_review_v031_a6.py`, `window_layout_v030_a17.py`,
  `depot_review_v019_a2.py`: splittere, eier/fokus, lesbar arkivdelkontekst.
- `professional_report_v027_a32.py`, `report_context_v031_a25.py`,
  `qa_complete_report_v023_a13.py`: valgt depotbeslutning, fellesmerknader,
  kildeposter, vedlegg og mottakeravgrensning.
- `report_documents_v032_a4.py`, `report_process_v030_a23.py`: valgfrie
  PDF/DOCX fra eksisterende HTML, før manifest/frysing; ingen ny kontroll.

## v0.3.2-a1 – samlet avviksvurdering

- r04: Faglige editorer bruker `gui_qt/window_layout_v030_a17.py:exec_guided`
  med egne roller, felles normalgeometri, maksimeringsknapp og størrelsesgrep.
  KS-editoren og struktur-editoren har vertikale splittere. Tilhørende
  note-, objekt-/evidens-, periode-, depot-, profil- og rapportdialoger
  bruker samme policy fra struktur-/avviksvei og relevante legacy-innganger.

- r03 (revidert r02): `app/professional_review_themes_v032_a1.py`: lesbar tittel,
  eksisterende versjonerte statusregler og avgrenset samordning av
  M052/N5.15, M053/N5.22, M054/N5.25 fra komplett verifisert A12-indeks.
  Lesbar Qt-tabell; kildeposter og DWM-objektantall skilles. Heluttrekkstema uten utledet objektidentitet, også eldre inline-evidens. Valgt samordnings-
  grunnlag inngår i A13s additive group_review, begge kilder i rapporten.

- `app/professional_review_v031_a6.py`: eksisterende sidevise KS,
  preview_group_batch/save_group med eksplisitt collective-argument.
  Bekreftet binding inkluderer statusfordeling, eksakt scope og
  medlemsnøkler. Gjenbruk gammel avklaringskontrakt for tidligere kall.
- `gui_qt/professional_review_v031_a6.py`: samme trinn 6/editor/arbeider,
  eksplisitt samlet handling. `app/validation_presentation_v030_a2.py`
  viser gruppeproveniens i eksisterende funndetalj.
- `qa_paged_review_v023_a12` og `qa_review_v021_a13` (reporting):
  låst re-preflight, per-funn append-only-event med additiv group_review
  (ID, opprinnelig antall, gruppe/omfang/nivå/kildestatus); verifiseres
  med eksisterende SHA. Ingen ny persistent samling eller statusmodell.
- `qa_complete_report_v023_a13`: mottakerfiltrert gruppeoversikt og
  anker fra detaljrad; JSONL/CSV har gruppe-ID og planlagt antall.
  `professional_report_v027_a32` bruker samme oversikt; frosset A23 og
  eksisterende A33-status leser per-funn hendelser. Legacy review_html
  samler eksplisitt linkede eventer, ikke lik tekst.
- Regresjon: test_v032_a1_collective_review; behold test_v031_a32,
  test_v031_a14, test_v023_a13 og A32/A23. Native akseptanse åpen.

## a36 – kompakte søyler og merknader/depot

- r02: `compact_widths` fordeler hele viewporten, `column_width` skalerer
  med kategoriavstand og skrifthøyde. `panel_mode_key` isolerer depotstatus
  fra global grafikkpreferanse; `assessment_chart_rows`/
  `verified_ks_scope` hindrer diagram av uverifisert KS.

- `app/extraction_review_v031_a36.py`: breddedisponering og
  etikettforkortelser, A32-projeksjon av eksisterende merknader med
  SHA/omfang, A24-vurderingsfordeling og eksplisitt A33-øyeblikksbilde.
- `gui_qt/extraction_charts_v031_a35.py`: AdaptiveBarChart bruker
  kompakt kategori-pitch, vertikal etikett ved tilstrekkelig høyde og
  nøyaktige hoverdata.
- `gui_qt/extraction_review_v031_a36.py`: eksplisitt merknad til
  eksisterende Analyse-mål via depot_annotations.json; historikk fra
  samme ledger. Ingen separat lagring eller vedtak.
- `gui_qt/combined_review_v031_a16.py`: felles scope-bundet
  depotvurderingseditor for trinn 5 og 7; direkte inngang til
  registreringstabellen. `validation_workspace_v030_a1` kontrollerer
  gjeldende jobb/Work/rapport/omfang ved åpning og lagring.

## a35 – valgbart innhold i trinn 5

### a35-r03 – adaptiv diagramgeometri

- `extraction_dashboard_v031_a35`: chart_orientation, chart_groups,
  archive_part_groups; bevarer separate skalaer, ukjent og stabile scope-ID-er.
- `extraction_charts_v031_a35`: AdaptiveBarChart (selvstendig rullbar
  tegneflate), ResponsiveYearChart (gjenbruk av YearBarChart),
  orientation_button med lokalt QSettings-valg via ExtractionHomePanel.
  BarDelegate benyttes bare i kombinert modus.

### a35-r02 – grafiske verdifordelinger

- `app/extraction_dashboard_v031_a35.py`: `STANDARD_FIELDS`, eksisterende
  A130-felt for 15 av 17 historiske metadata-ID-er, M500/M502, Avskrivning,
  `value_state` fra eksisterende versjonerte standard-/semantikkregistre,
  `chart_rows` med separat målingsskala, `puid_segments` med avstemming
  mot samlet inventar og første valgte PUID per fil.
- `gui_qt/extraction_charts_v031_a35.py`: native ikonknapper,
  `BarDelegate` (samme tall og sortering), `PuidStrip`.
  `ExtractionHomePanel` benytter globalt/individuelt QSettings-valg,
  målefilter og eksisterende årsgraf med alternativ årstabell.
- `test_v031_a35_dashboard.py`: scope, verdilistedekning, fargeregler,
  PUID-avstemming, separate skalaer og native visningsbytter.


- `app/extraction_dashboard_v031_a35.py`: panelidentiteter, tematiske
  måledefinisjoner fra `report_content_a201`, eksakt A130-lesing via
  `individual_analysis_v027_a46.read_bound_test`, entydig arkivdel,
  begrenset kategorivisning og A250-/Siegfried-projeksjon.
- `app/extraction_home_v031_a5.py`: samme eide leserarbeider fyller
  modellen. Ingen nye Source-/Work-skrivinger eller registerbygging.
- `gui_qt/extraction_home_v031_a5.py`: eksisterende fire layoutvalg
  og basispaneler; separate innholdsknapper, felles omfangsvelger,
  dynamisk ekstra splitterflate og lokale QSettings per panelkombinasjon.
  Eksisterende navigasjonsmål og vurderingsstatus beholdes.
- `tests/test_v031_a35_dashboard.py`: omfang, ukjent/null, autoritativ
  evidens, avgrenset kategoriliste, PUID-omfang og Qt-panelbytte.

## a34 – uttrekksoversikt og oppstart

- r06: `PART_COUNT_COLUMNS` / `part_count_values` fra eksisterende
  A250-projeksjon; Mapper, Registreringer, Dok.beskr. og Dok.objekter
  i arkivdeltabellen, med numerisk sortering og null/ukjent adskilt.

- r05: `extraction_navigation_v031_a5.CompactControlTop` flytter eksisterende
  v022-velger til v020-verktøylinjen; ved retur restore av samme widgets,
  stretch og signalruter. `compact_control_top` avgjør kontekst. Ingen
  duplisert jobbregister eller endret lagringssemantikk.

- r04: `panel_layout` / `proportional_sizes` styrer topologi og piksler;
  `ExtractionHomePanel.layout_buttons` er en eksklusiv ikonknappgruppe.
  Native ResizeToContents i opt-in fit_table, der eksplisitt kolonnedrag
  bytter til interaktiv modus. Nye lokale layout- og kolonneidentiteter.

- r03: ExtractionHomePanel gjenbruker panelene ved layoutbytte; lokal QSettings
  lagrer preset og splitterstørrelser. Extraction_navigation styrer kompakt
  topp kun på trinn 5. YearBarChart har horisontal visning med vertikal årsrulling.
  Fit policy beholder Qt-geometrisignaler under automatisk breddejustering.

- r02: opt-in brukerdrag i `window_layout_v030_a17.fit_table`; ny lokal
  kolonneidentitet for feilaktig lagrede bredder. Kompakt chart-modus og
  rulleområde rundt evidens, separat handlingsrad.

- `gui_qt/run_planning_v027_a58.before_start`: valgfrie indeksoperasjoner
  avgjør om automatisk ressursdialog vises. Snapshot-binding og ordinær
  preflight er uendret; manuell planlegger er tilgjengelig.
- `app/extraction_home_v031_a5.annual_overview`: aggregerer eksisterende
  A250 årsserier, markerer delgrunnlag og beregner rest mot lagrede totaler.
- `gui_qt/extraction_home_v031_a5.ExtractionHomePanel`: grafiske kort,
  eksisterende kolonnepolicy med nye initialbredder, årsomfang fra stabilt
  radvalg. Gjenbruker `YearBarChart` med valgfri stablet tegning; øvrige
  brukere av samme graf beholder gruppert standard.
- Regresjon: `test_v031_a34_extraction_overview.py`, tidligere a7, a29/a30.

## a33 – indeksstatus og Innsyn (QA-12)

- `gui_qt/index_batch_v027_a54.py`: initial_status er passiv,
  refresh_all er eksplisitt fullverifisering gjennom
  `app/index_status_v027_a55.py`. Preflight og kjørevalg beholdes.
- `app/index_observation_v030_a19.Store`: strukturerte aggregater i
  tilleggstabell i samme lokale database, eksakt observasjonsbinding.
  Eldre observasjoner virker uten aggregater; ukjent ved manglende data.
- `app/index_summary_v031_a33.py` og
  `gui_qt/index_summary_v031_a33.py`: avstemte tellekategorier,
  statusroller, responsive paneler og dekningsstolpe.
- `gui_qt/portable_insight_v027_a52.py` og
  `gui_qt/insight_search_v027_a54.py`: historisk startvisning og
  behovsstyrt `app/insight_search_v027_a54.load_basis(documents=True)`.
  Dokumentplan og dyp indekskontroll før faktisk fulltekstsøk.
- `gui_qt/document_index_v027_a53.CoverageDialog`: valgfritt
  startfilter etter eksplisitt verifisert lesing fra indeksdialogen.
  Eksisterende retry/kvitteringer, preflight og logg beholdes.
- Tester: `test_v031_a33_index_status.py`, oppdatert
  `test_v027_a54_insight_indices.py`. Native Windows gjenstår.
  Se [plan og testmatrise](plans/DWM-ENDRINGSFORSLAG-INDEKSSTATUS-A270-A280.md).

## a32 – gruppeavklaring i puljer (QA-06)

`app/professional_review_v031_a6.preview_group_batch` leser
neste inntil 100 uvurderte forekomster i eksakt gruppenøkkel,
arkivdel, nivå og kildestatus; `save_group` kontrollerer
funnnøkler, uvurdert total og A12-revisjon på nytt under
`qa_review_v021_a13.review_writer`. A12s `_checked_review_context`
og `_checked_review_row` deles av individuell og puljevis
lagring; `_save_clarification_batch_locked` verifiserer
kilde/indeks/ledger, bruker A13s eksisterende hendelsesmodell og
kontrollerer revisjonen underveis. Skrivelås utenfor ledgeren
og atomisk publisering med eksisterende atomic_publish-hjelper.
Ingen egen gruppetabell eller beslutningsstatus.
`gui_qt/professional_review_v031_a6` bruker eksisterende
vurderingsdialog og arbeider; stoppflagget avbryter mellom hendelser,
ikke QThreadens resultatsignal. A32/A33, komplette KS-rapporter
og frosset mottakerpakke leser samme A13-hendelser som før.
Regresjon: tests/test_v031_a32_group_batches.py og a14.

## a31 – journal og periode (QA-05)

`app/journal_period_v031_a31` projiserer lagret A130 fra eksakt
A46-kontekst ved `validation_workspace_v030_a1.load_session`.
`individual_analysis_v027_a46.read_bound_test` verifiserer også
råstatus ved utilgjengelig test, uten å autorisere dens måleverdier.
A210/A250-bundet Arkade-lesing gjenbruker
`validation_presentation_v030_a2.verified_arkade_source` og
`qa_control_coverage_v023_a18._read_arkade` med valgfritt,
avgrenset meldingsutvalg. Bevarer A18s øvrige kontrakt.
`review_context_v031_a15`, `professional_review_v031_a6`,
`review_period_v031_a16` og `combined_review_v031_a16` viser
grunnlaget i eksisterende trinn 6–7. Ingen ny persistent modell.
Regresjon: tests/test_v031_a31_journal_period.py.

## a30 – årsdiagram (QA-02)

`gui_qt/result_center_v018_a13.YearBarChart` er fortsatt felles
diagram for de fem uavhengige seriene. Egen QAbstractScrollArea
med viewportmaler: legend, Y-akse og rutenett har faste koordinater,
år/søyler tegnes i klippet plotområde med scrollbar-offset.
`annual_chart_layout_v031_a30` beregner synlige år, akseverdier
og linjebryting i logiske px; `annual_controls_v031_a30.AnnualControlLayout`
bryter eksisterende serie- og modusvelgere uten å erstatte dem.
Analyse (a3/Workshop a29), Resultatvisninger (a13/a0113),
AnnualCounts i faglig gjennomgang og kompatibel valideringsflate
bruker samme diagram uten ytre horisontal scroll. Ingen nye
dataprojeksjoner, kildelesinger, Work-skriving eller rapportendringer.
Regresjon: tests/test_v031_a30_annual_chart.py.

## a29 – vinduspolicy og tabeller (QA-01)

`gui_qt/window_layout_v030_a17` gjenbruker ModeGeometry/fit_normal
for eier-/skjermforankret normal åpning (guided_rect,
open_guided_geometry, exec_guided). Størrelsespreferanser avgrenses
til aktuell skjermsignatur, ikke eldre Qt-maksimering. ExtractionWindowMemory
i extraction_navigation_v031_a5 bevarer normaltilstand før trinn 5;
ModeController lagrer ikke midlertidig trinn 5 som hovedgeometri.
Arbeidsflate, referanser, PUID, struktur, sjekkliste og trinn 7 bruker
samme dialogpolicy for veiledede innganger. fit_table gjenbrukes i
extraction_home_v031_a5 og combined_review_v031_a16; splitter og
tabellbredder har lokale QSettings-nøkler. console_alert_v0114_a1
gjenkjenner signerte skjermkoordinater uten å endre klassifiseringsgrenser.
Regresjon: tests/test_v031_a29_guided_geometry.py og eksisterende
navigasjons-/tabelltester. Ingen endring av Work eller rapportmotor.

## a28 – avviksorientert arbeidsvei (QA-10)

**r02:** `reporting/depot_metadata._write_json_atomic` gjenbruker
`core/atomic_publish_v030_a26.publish_atomic` med unik lokal midlertidig
fil og avgrenset retry ved WinError 5/32/33. Permanent feil propageres
ut; tidligere JSON beholdes. Regresjon i `tests/test_v017_a1_depot_metadata.py`.

`app/extraction_home_v031_a5.action_scope` bruker entydig system-ID fra
valgt modellrad. `gui_qt/validation_workspace_v030_a1.home_route` binder
rapport og omfang videre til eksisterende GuidedReview/V46.
`app/structure_review_v031_a8.findings_context_rows` gjenbruker lagrede
rapportmålinger; periodevisning bruker eksisterende review_context og
AnnualCounts/PeriodMatrix. GuidedReview beholder gruppe/filter ved
spesialistretur, og gjenbruker låst KS-omfang uten sikker arkivdel.
`gui_qt/checklist_v021_a15.open_bound_checklist` åpner eksisterende
sjekkliste/METS fra trinn 6 og 7 med jobb-, rapport- og omfangsvakt.
Ingen ny vurderingsledger eller rapportmotor. Regresjon:
`tests/test_v031_a28_findings_route.py`.

## a27 – felles A29-lesing (QA-04)

`app/document_index_v027_a29.py` (register_status/find_saved_register/_cached) → `app/validation_workspace_v030_a1.py` (document_register_status/load_scope) → eksisterende A46-målerader og `app/document_workflow_v031_a7.py` (reference_summary/reference_controls). Begge Qt-arbeidsflater bruker samme referansedialog (kategori og omfang). `app/review_overview_v031_a13.py` og `app/validation_presentation_v030_a2.py` velger målerader. A265 gjenbruker Work-verifisering; planmarkøren i index_projection_v027_a55 er separat. Regresjon: tests/test_v031_a27_reference_workflow.py.


Testpublisering: `tests/run_tests.py` anonymiserer brukernavn i lokale
hjemmestier ved skriving av Markdown-rapport, ikke i konsollen,
testutfall eller Work. Se [Testing](TESTING.md) og AGENTS.md.

## a26 – komplett KS for kanonisk Work (QA-03)

`qa_decision_v021_a12._external` bruker `qa_work_snapshot_v022_a3._linked_arkade`
ved depotbundet Arkade-import, også når A220 har avgrenset forhåndsvisning.
A8 strømleser ved hjelp av A260s parser; kanonisk nøkkelmodus bevarer
historiske tekstfelter, egen cacheidentitet og verifisert kilde-SHA.
A12 leser alle forekomster fra A8; A13s persistente vurderingsledger,
A33, A32, A23 og rapporteksport beholdes. Første identiske funn
bevarer nøkkel; senere identiske kildeforekomster får nøkkel med
eksakt A260-funn-UID. Nye Arkade-vurderinger binder normalisert SHA
i tillegg til depot-SHA. Gamle vurderinger uten dette feltet beholder
opprinnelig binding (jobb, depot-SHA og funnnøkkel).
`app/ks_workshop_v022_a12` strømleser store native testtabeller og
bruker blokkvis kildehash. `tests/test_v031_a26_complete_ks.py` bruker
reell kanonisk byggesti og eksisterende side-/rapport-APIer.

## a25 – mottakeravgrenset depotrapport (QA-09)

**r02:** A32 `_Sources` og `_safe_file` normaliserer Work før
inneholdskontroll. `analysis/canonical_preservation_v0115_a15.py`
gjenbruker `core/atomic_publish_v030_a26.py` ved Windows-lås;
eksisterende mål forblir uendret.

A32 `Catalog.report_model` er allerede SHA-verifisert.
`reporting/report_context_v031_a25.py` renderer fra modellen og valgte
A32-rader, gjenbruker A16-årsdiagrammer og periodekandidat; ingen
Source/Work-søk. A32 `default_depot_choices` brukes kun som GUI-forslag;
A13 beholder direkte KS-flagg, A15 sjekklistevalg, A23 kopierer bare
mottakerens filer og verifiserer frosset katalogrevisjon.
`depot_report_builder.py` skiller eldre materialiserte depotvedtak
fra teknisk status; `report_package_a16.py` merker forskjellen fra
jobblisterapporten. Sjekklistekatalogens hendelses-SHA er uendret.

## a24 – felles vurderingslesing (QA-08)

`reporting/assessment_status_v031_a24.py` gjenbruker A32s
`_depot_rows`, `_part_depot_rows`, `_period_rows` og A33s
omfangsmodell. `read_status` leser eksakt rapport/SHA og eksisterende
registrefiler uavhengig av KS; `partial_model` er kun en lesende
A33-kompatibel delprojeksjon, aldri komplett rapportgrunnlag.
`period_assessment_a16.work_assessment_path` og
`assessment_binding_error` samordner gammel/nåværende Work og
periodegrunnlag. Trinn 5/6 bruker samme leser, trinn 7/Analyse bruker
full A33 der mulig, ellers delstatus. `app/result_evidence_v018_a13`
og `app/depot_review_v019_a2` beholder eksisterende editorer og
historikk; periodestatus kontrolleres mot samme kandidat/run.

## QA-08–11 – kartlagt gjenbruk (plan 2026-12-16)

| Område | Eksisterende kode som skal undersøkes og gjenbrukes først |
| --- | --- |
| Uttrekk/arkivdel | `noark5_workflow/analysis/depot_assessment.py`: record/materialize/load; `app/depot_review_v019_a2.py`: record_part_decision/record_depot_review; `gui_qt/depot_review_v019_a2.py`: DepotDecisionDialog/DepotReviewPanel. |
| Perioder | `noark5_workflow/reporting/period_assessment_a16.py`, review_context_v031_a15 og review_period_v031_a16; bevar kilder og individuell arkivdelidentitet. |
| Struktur/merknader/PUID | `app/structure_assessment_v031_a19.py`, `structure_review_v031_a8.py`, `app/analysis_annotations_v027_a4.py`, `collection_annotations_v027_a31.py`, `noark5_workflow/analysis/depot_annotations.py`; `reporting/structure_assessment_projection_v031_a20.py` og A32s _annotation_rows. |
| KS og avhengighet | QA-03/04 nedenfor. A12/A13 direkte funnledger, A32/33 og A23; ikke omgå indeks-/SHA-verifisering. |
| Samlet status | `noark5_workflow/reporting/professional_status_v027_a33.py`: build_status, status_for_analysis, records_for_scope; `app/combined_review_v031_a16.py`, `gui_qt/combined_review_v031_a16.py`; kontroller aktiv refresh etter lagring/retur/modusbytte. |
| Sjekkliste | `noark5_workflow/reporting/qa_checklist_v021_a15.py`: latest_checklist, record_checklist, attach_checklist, checklist_html; `gui_qt/checklist_v021_a15.py`. _checklist_rows i A32 bruker eksplisitte mottakervalg; A33 har separat sjekklisteprojeksjon. |
| Eldre vurdert HTML / hovedrapport | `noark5_workflow/analysis/depot_report_builder.py` (write_depot_report_html) og `depot_assessment.py` (materialize_assessed_report); `reporting/report_package_a16.py`, `period_report_a18.py`, `archive_part_annex_a18.py`, `yearly_volume_a16.py`. Kartlegg aktive innganger før sammenkobling. |
| Felles rapport | `noark5_workflow/reporting/professional_report_v027_a32.py`: load_catalog/select_rows, _depot_rows/_part_depot_rows/_period_rows/_checklist_rows; `report_process_v030_a23.py` og `gui_qt/report_process_v030_a23.py`: FrozenReportDialog. Test mottaker, historikk, manifest og ny revisjon. |
| Avviksvei | `app/professional_review_v031_a6.py`, `gui_qt/professional_review_v031_a6.py`, `gui_qt/extraction_home_v031_a5.py`, CombinedReview; behold eksisterende detaljinnganger. |

Kartlegging av relevante filer, ikke påstand om verifisert aktiv
installasjonskjede for alle arbeidsflater; dette avklares ved hvert
inkrement. Gjenbruk eksisterende milepæltester for A15, A19, A32,
A33, A23, a19/a20, a22/a23 og bygg syntetisk ende-til-ende-matrise
for app → vurdering → app → rapport. Ingen reelle arkivverdier i test.

## QA-01–07 – kartlegging og gjenbruk etter a23

Se [roadmap](TODO-ROADMAP.md) og [backlog](plans/DWM-BACKLOG-CONSOLIDATED.md).
Identifiser aktiv installasjonskjede før endring; dette er plan, ikke ny kode.

| Område | Eksisterende kode og gjenbruk |
| --- | --- |
| QA-01 vindu/GUI | gui_qt/extraction_navigation_v031_a5.py (geometrioverganger), validation_workspace_v030_a1.py (ruter), mode_geometry_v027_a57.py, window_placement_v0110_a3.py, main_v022_a10.py, app/window_geometry_v022_a10_2.py, console_alert_v0114_a1.py (is_minor_windows_geometry_adjustment). Tabeller: gui_qt/extraction_home_v031_a5.py, analysis_overview_v030_a22.py. |
| QA-02 diagram | gui_qt/result_center_v018_a13.py: YearBarChart har fast forklaring/akse; annual_chart_layout_v031_a30 (plot/rulling), annual_controls_v031_a30 (bryting), analysis_workspace_v027_a3.py, result_center_v0113_a1.py, review_period_v031_a16.py (AnnualCounts), validation_workspace_v030_a1.py. |
| QA-03 KS | app/validation_workspace_v030_a1.py (load_session) → noark5_workflow/reporting/qa_workflow_v022_a3.py (build_review_snapshot_v022_a3) → qa_decision_v021_a12.py (build_snapshot/_external) når A210 finnes; a26 bruker verifisert komplett A8 i stedet for MAX_ISSUES ved depotbundet import. Gjenbruk qa_work_snapshot_v022_a3.py, qa_paged_v023_a8.py, qa_paged_review_v023_a12.py, qa_a260_v023_a6.py der kontrakten holder. Sjekk A13/A32/A33 og funnnøkler. |
| QA-04 A29 | noark5_workflow/operations/document_register_v031_a10.py, app/workflow_dependencies_v022_a7.py, run_profiles_v022_a8.py/a9; app/document_index_v027_a29.py (register_status/find_saved_register), document_scope_v027_a29.py, document_workflow_v031_a7.py (reference_summary), validation_workspace_v030_a1.py; gui_qt/document_references_v031_a3.py, professional_review_v031_a6.py, workshop_analysis_v027_a29.py. |
| QA-05 journal | app/journal_period_v031_a31.py (A46/A18, avgrenset kildevis diagnostikk), noark5_workflow/analysis/period_reconciliation.py, app/review_context_v031_a15.py (period_rows/period_comparisons), gui_qt/review_period_v031_a16.py, config/noark5/tests/xpath_catalog_2026_05_26.json og config/noark5/external/arkade5_test_catalog.json / dwm_arkade5_mapping.json (N5.59/60 delvis relasjon). |
| QA-06 gruppe | app/validation_findings_v031_a4.py, app/professional_review_v031_a6.py (query/preview_group_batch/save_group og GROUP_BATCH_SIZE), gui_qt/professional_review_v031_a6.py, A12/A13 ledger, A32/A33 og frosset rapport. |

Utvid eksisterende regresjoner: test_a10_window_geometry_setup,
test_v0114_a1_window_positions, test_window_placement_a17,
test_v027_a29_workshop, test_v031_a23_puid_period, test_v023_a8_paged_qa,
test_v023_a12_paged_review, test_v031_a10_document_register,
test_v031_a3_reference_diagnostics, test_v031_a7_document_workflow,
test_v031_a15_review_context, test_v031_a16_combined_review,
test_v031_a14_review_progress. Ikke innfør alpha-låser.

## v0.3.1-a23

- A29: `app/document_index_v027_a29.py` register_status og
  find_saved_register; `gui_qt/workshop_analysis_v027_a29.py`
  DocumentWorkerV29 og guided preview; trinn 5/6 via
  `validation_workspace_v030_a1.py`. A265 eksisterende etterarbeid.
- Periode: `app/review_context_v031_a15.py` period_comparisons,
  `gui_qt/review_period_v031_a16.py` AnnualCounts/PeriodMatrix,
  `professional_review_v031_a6.py` og `combined_review_v031_a16.py`.
  Eksisterende PeriodReviewDialog og period_assessment_a16, A33.
  Regresjonstest `tests/test_v031_a23_puid_period.py`.

## Masterplan: gjenbruk før ny GUI

| Område | Aktiv/eksisterende kode å kartlegge eller gjenbruke |
| --- | --- |
| Trinn 5 / dobbeltklikk | `app/extraction_home_v031_a5.py`: structure_route; `gui_qt/extraction_home_v031_a5.py`: open_structure; `gui_qt/validation_workspace_v030_a1.py`: home_route, guided_review; tester a11 og a5 r02 |
| Trinn 6 | `gui_qt/professional_review_v031_a6.py`, `app/professional_review_v031_a6.py`, `app/structure_review_v031_a8.py`; eksisterende `validation_workspace_v030_a1` og `analysis_overview_v030_a22`; a13 `app/review_overview_v031_a13.py` velger eksisterende målerader, `GuidedReview` eier fast nivåmeny, full måleverditabell og Analyse-inngang |
| Tematisk Analyse | Installeres via `gui_qt/__main__.py` og `analysis_workspace_v027_a2`/a4 med senere wrappers frem til aktiv `window._analysis_dialog_class` (DAKM, PUID, detalj, tabellbredder). a13: `thematic_analysis` i `validation_workspace_v030_a1` åpner denne, ikke en ny tematisk arbeidsflate. |
| PUID/filreferanser | Se tabellen nedenfor; a29, a46, document_workflow_v031_a7 og metadata_distribution_v027_a47. |
| Avvik og vurdering | eksisterende `app/validation_findings_v031_a4.py`, `app/professional_review_v031_a6.py`, `gui_qt/ks_paged_v023_a12.py`; a14: read-only query med filteruavhengige statusantall, egen prioritet, group_preview/save_group via save_existing; GuidedReview viser faktisk funnfremdrift; KS-lenke i thematic_analysis. Bokmerke i QSettings, ikke Work-ledger; tester test_v031_a14_review_progress |
| Periode / journal / sammenheng | `app/review_context_v031_a15.py`: rapportens period_reconciliation, A46 Rows fra valgt omfang; `GuidedReview` kontekstfaner, temainngang i thematic_analysis, eksisterende matrix. Ingen ny kjøring eller vurderingslager. Tester test_v031_a15_review_context. |
| Periode og antall (a16) | `app/combined_review_v031_a16.py`: annual_projection fra A15 Rows; `gui_qt/review_period_v031_a16.py` bruker YearBarChart i result_center_v018_a13. Ingen nye tellinger. |
| Trinn 7 (a16) | `gui_qt/combined_review_v031_a16.py` utvider ProfessionalStatusDialog A33, `app/combined_review_v031_a16.py`: restpoints/scope_part. Aktiv installasjon via extraction_navigation_v031_a5 og validation_workspace_v030_a1; eksisterende ReportSelectionDialog A32, FrozenReportDialog A23, DepotDecisionDialog A19 og eksakt Session. Tester test_v031_a16_combined_review. |
| MP-12 sluttport (a21) | Samme handlingsroller i PUID/spesialister og eksplisitt returtekst i `professional_review_v031_a6.py`, `combined_review_v031_a16.py`, `professional_status_v027_a33.py` og inngangene i `validation_workspace_v030_a1.py`. `tests/test_v031_a21_release_candidate.py` kombinerer strukturhistorikk, KS-leser, depotvedtak og frosset rapport; native retursjekker når Qt er tilgjengelig. |
| MP-12-r02 | `gui_qt/workshop_v027_a37.py`: eksisterende ObjectBrowserV37/A8 med eksakt global type, uavhengig neste/forrige nivå, filterreset og eksplisitt rebuild via samme A5-reader. `app/noark_navigation_v027_a37.py`: tomt objektutvalg forklares mot rapportert antall i eksakt omfang. `gui_qt/noark5_format_overview_v027_a9.py`: felles MIN/MAX-rolle; GuidedReview ordinære snarveier. Tester `test_v031_a21_r02_object_navigation`. |
| MP-11 samlet rapport (a20) | `noark5_workflow/reporting/structure_assessment_projection_v031_a20.py` projiserer siste vurdering inn i A32; A33 og trinn 7 summerer separat fra KS; A23 fryser og eksporterer valgte poster. `gui_qt/action_priority_v031_a20.py` gir eksplisitte handlingsroller, profiltilpassede og symmetriske navigasjonspar i hoved-/spesialistdialoger; `appearance_v0110_a3.py` oppdaterer rollene ved profilbytte. Tester `test_v031_a20_structure_report`. |
| MP-10 direkte strukturvurdering (a19) | `app/structure_assessment_v031_a19.py` identitet, historikk og lagring i eksisterende `noark5_workflow/analysis/depot_annotations.py`; GuidedReview i `gui_qt/professional_review_v031_a6.py` med status/fremdrift og eid arbeider; felles editor `gui_qt/structure_assessment_v031_a19.py` også i A8 objektvisning. A29-observasjoner bundet til verifisert indeks i `validation_workspace_v030_a1`. KS-register og rapportprosess uendret; test `test_v031_a19_structure_assessment`. |
| MP-09 praktisk skjermgjennomgang (a18) | `app/review_presentation_v031_a18.py` velger og formaterer eksisterende målerader, andeler og kildeforklaring; `app/structure_review_v031_a8.py` rapportbundet arkivdeldetalj; GuidedReview i `gui_qt/professional_review_v031_a6.py`; PUID i V46 og a5-layout; `noark5_workflow/analysis/a17_xpath_stream.py` retter predikat not(text()) for ny kjøring. Test `test_v031_a18_review_presentation`. Ingen nye registre. |
| MP-13 (a22) | `app/combined_review_v031_a16.py`: THEMES, theme_points, can_follow; `gui_qt/combined_review_v031_a16.py`: tematisk status/eksplisitt scope og restpunktretur; `app/professional_review_v031_a6.py`: is_a33_unassigned, query; `GuidedReview` låst og gjenbruker parent-session via validation_workspace_v030_a1. A13 save_existing, A32/A33 og A19/A23 uendret. Tester test_v031_a22_combined_conclusion. |
| MP-08 stabilisering (a17) | A33 beholder full status og får seleksjons-/registreringsfilterkroker; CombinedReview bruker eksakt scope-ID med `exact_scope_row`, viser kompakte kolonner, pinnet omfang ved lagring, og oppdaterer den delte Session ved verifisert status. Ingen ny registermodell. AnnualCounts har kildeverktøytips og sum i alle visninger. Tester test_v031_a17_review_stabilization. |

Målbilde og akseptanse: [designreferanse](design-reference/noark5/PRODUKSJONSLINJE-OG-FAGLIG-GJENNOMGANG.md).


## Snarvei: kontrollgrunnlag, dokumentreferanser, PUID og etterarbeid (a11)

Se [teknisk etterarbeidsplan](workflow/ETTERKONTROLL-OG-EVIDENSAVHENGIGHETER.md)
for grenser, status og akseptanse. Filnavn inneholder historiske versjoner;
dette betyr ikke at funksjonen er utfaset. Verifiser aktiv import/installasjon
før endring.

| Funksjon | Eksisterende inngang / kode | Tester |
| --- | --- | --- |
| Operasjonsgraf og ny workflow | `app/workflow_dependencies_v022_a7.py` – `BY_ID`, `BY_NUMBER`, `ensure_a7_processing`, `OPTIONAL_INDEX_IDS` | `tests/test_v027_a15_aftercare.py` |
| A265 planlagt A29 | `noark5_workflow/operations/document_register_v031_a10.py`; `app/document_index_v027_a29.py` – `selected_inventory`, `find_saved_register`, `build_document_index`; `app/run_profiles_v022_a8.py`, `app/run_profiles_v022_a9.py` | `tests/test_v031_a10_document_register.py` |
| Selektiv etterkontroll | `app/aftercare_v027_a15.py` – `affected_operations`, `aftercare_plan`, `execute_aftercare`; `app/aftercare_overview_v027_a26.py` – `aftercare_rows`; sjekk aktiv wrapper `app/repair_v027_a24.py` | `tests/test_v027_a15_aftercare.py`, `tests/test_v027_a26_aftercare_overview.py` |
| Lesende indeksstatus, preflight og eksplisitt indeksarbeid | `app/index_status_v027_a55.py` – `inspect_all`; `app/index_preflight_v027_a54.py` – `inspect`; `app/index_execution_v027_a55.py` – `run_afterwork`; `app/index_session_v030_a31.py`, `app/index_activity_v030_a32.py`, `gui_qt/index_activity_v030_a32.py` | `tests/test_v027_a55_index_integration.py`, `tests/test_v030_a31_index_status.py` |
| Valgt rapportrevisjon, lagret Arkade/Siegfried | `app/validation_workspace_v030_a1.py`; `app/validation_presentation_v030_a2.py` – `verified_arkade_source`, `saved_inventory`; `noark5_workflow/reporting/qa_control_coverage_v023_a18.py`; `app/control_coverage_v030_a21.py` – `arkade_report_rows` | `tests/test_v023_a18_control_coverage.py`, `tests/test_v030_a21_control_coverage.py`, `tests/test_v031_a9_saved_document_controls.py` |
| A29, filregister og avstemming | `app/document_index_v027_a29.py` – `build_document_index`, `_cached`, `map_attested_xml`, `reference_database`, `reference_counts`, `reference_page`; `app/noark5_document_workbench_v027_a6.py` – register- og filkontrakt | `tests/test_v031_a3_reference_diagnostics.py`, `tests/test_v031_a7_document_workflow.py`, `tests/test_v027_a29_workshop.py` |
| Trinn 6 dokumentreferanser og PUID | `gui_qt/professional_review_v031_a6.py` – `open_references`, `open_formats`; `app/document_workflow_v031_a7.py` – `reference_controls`, `reference_summary`; `gui_qt/document_references_v031_a3.py` – `ReferenceDialog` | `tests/test_v031_a9_saved_document_controls.py`, `tests/test_v031_a7_document_workflow.py` |
| Ny start / fortsett i trinn 6 | `gui_qt/extraction_navigation_v031_a5.py` – `set_step`; `gui_qt/extraction_home_v031_a5.py` – `resume_review`; `app/professional_review_v031_a6.py` – `entry_cursor`, `preference_key` | `tests/test_v031_a11_review_navigation.py`, `tests/test_v031_a5_r02_navigation_profile.py` |
| Nivåspesifikk navigasjon og A210-hovedtall | `app/professional_review_v031_a6.py` – `specialist_actions`, `structure_summary`; `app/validation_workspace_v030_a1.py` – `inventory_total_rows`; `gui_qt/professional_review_v031_a6.py` – `_refresh_after_specialist`; `gui_qt/individual_analysis_v027_a46.py` – `configure_guided_entry` | `tests/test_v031_a11_review_navigation.py` |
| Eksisterende PUID MIN/MAX | `gui_qt/workshop_analysis_v027_a29.py` – `Noark5ControlWorkspaceV29.attach_saved_inventory`, `_start_index`; eksisterende A6-workbench og senere utvidelser | `tests/test_v027_a29_workshop.py`, `tests/test_v031_a9_saved_document_controls.py` |

Målet med dette dokumentet er at en utvikler eller AI raskt skal finne riktig lag uten å lese hele kodebasen først.

## Nåværende hovedflyt

```text
Desktop GUI -------------------+
                               |
CLI: noark5_workflow/cli.py ---+
                               |
                               v
                     JobPreflight
              noark5_workflow/core/preflight.py
                               |
                               v
                      BatchRunner / JobRunner
       noark5_workflow/core/batch_runner.py
         noark5_workflow/core/job_runner.py
                               |
                               v
                     Executor boundary
              noark5_workflow/executors/
                               |
                               v
                         Operation
              noark5_workflow/operations/
                               |
                               +--> Noark source model
                               |    noark5_workflow/sources/
                               |
                               +--> output/report/package
                               |
                               +--> central PREMIS logger
                                    noark5_workflow/core/premis_logger.py
```

GUI og CLI skal ikke implementere analyse eller pakking direkte. Operasjoner skal ikke omgå executorlaget når de kjøres gjennom workflow.

## Flergrensesnitt-flyt

GUI og CLI er nå konkrete innganger. Senere API-/servergrensesnitt skal bruke samme underliggende jobb-/workflow-/executorlag.

```text
Desktop GUI --------+
CLI ----------------+--> Preflight / BatchRunner / JobRunner --> Workflow / Job --> Executor --> Operation
framtidig API ------+
```

`JobPreflight`, `BatchRunner` og `JobRunner` er den implementerte delte kjøregrensen for lokal jobb-/batchkjøring. Jobb-, jobbliste- og workflowfunksjoner som skal være tilgjengelige fra flere klienter skal ikke implementeres bare i GUI- eller CLI-handlere.

Den offentlige `n5wf`-kommandomodellen dokumenteres i `CLI.md`.

## Viktige moduler

### `noark5_workflow/cli.py`

CLI-adapteren. Leser kommandoer/argumenter, laster `.n5jobs`, bruker `JobPreflight`, `BatchRunner`, `JobRunner` og `LocalExecutor`, skriver terminalstatus og returnerer definerte exit codes. Skal ikke utvikles til en separat workflow-motor.

### `noark5_workflow/core/preflight.py`

GUI-uavhengig preflight for jobb-/batchkjøring. Håndterer sikre normaliseringer og rapporterer blant annet output-konflikter og behov for eksplisitt rerun-beslutning.

### `noark5_workflow/core/job_runner.py`

GUI-uavhengig kjøring av én `Job` gjennom executorlaget, inkludert execution cursor, checkpoints, output lock og status/resultat.

### `noark5_workflow/core/batch_runner.py`

GUI-uavhengig sekvensiell kjøring av en samling jobber ved å gjenbruke `JobRunner`.

### `noark5_workflow/core/context.py`

Felles kontekst for en workflow-kjøring. Skal etter hvert bære strukturerte resultater, lagringsroller og referanser som flere operasjoner kan gjenbruke.

### `noark5_workflow/core/operation.py`

Kontrakten for operasjoner. PREMIS-egenskaper skal deklareres her/av operasjonen; XML-skriving skal ikke ligge i domenefunksjonen.

### `noark5_workflow/core/premis_logger.py`

Sentral workflow-PREMIS, portert/adapted fra SIARD Workflow Manager. Denne skal være eneste standardmekanisme for workflow-PREMIS.

### `noark5_workflow/executors/`

Kjøregrense. `LocalExecutor` brukes nå. Fremtidig `RemoteExecutor` skal bevare samme operasjonskontrakt.

### `noark5_workflow/operations/dias_package.py`

DIAS/AIC-relatert pakking. Pakkenivået skal ikke endre kildeuttrekket. Fil/mappe-tillegg til package tree er et pakkevalg, ikke kildeendring.

## Planlagt analyseflyt

```text
Noark extraction
   |
   +--> arkivstruktur.xml
   +--> øvrige Noark XML
   +--> dokumenter/
            |
            v
   streamed/shared analysis model
            |
     +------+------+------+
     |      |      |      |
     v      v      v      v
   U1     U2     QA   reports
```

Store kilder skal ikke reparses for hver rapport når samme strukturdata kan gjenbrukes.

TAR-baserte Noark 5-kilder bør i tillegg kunne leses selektivt/strømmet uten full uttrekking når analysen tillater det. Dette endrer ikke den logiske analysemodellen over.

## Planlagt ekstern validatorflyt

```text
Operation
   |
   v
External tool adapter
   |
   +--> Arkade 5 CLI
   |
   v
capture exit/log/reports
   |
   v
normalized OperationResult
   |
   +--> workflow log
   +--> harvested analysis
   +--> relevant PREMIS event
```

Arkade 5 skal behandles som en uavhengig validator. Våre Python-kontroller skal kunne sammenlignes med resultatene, ikke skjules bak Arkade.

## Planlagt transfer/zone-flyt

```text
ORIGINAL_RECEIVED
       |
       | Transfer + SHA-256 verify + PREMIS
       v
QUARANTINE
       |
       | Transfer + verify + PREMIS
       v
WORKING
       |
       | validation / debug / reports
       v
FINAL_AIP
       |
       | explicit curated finalization
       v
AIC_OUTPUT
       |
       | final verification / transfer
       v
PRESERVATION_STORAGE
```

Kilde og destinasjon skal alltid være eksplisitte. Når bruker har valgt output, skal generert materiale ikke falle tilbake til kildens mappe.

## Batch og framtidig recursive-flyt

Den sekvensielle kjernen for en eksisterende jobbliste er implementert i `BatchRunner` og kan startes fra både GUI og CLI. Recursive discovery av nye kandidater er fortsatt planlagt.

```text
Recursive controller (planlagt)
   |
   +--> discover candidates
   +--> prequalify each candidate
   +--> construct normal Job / workflow
   |
   v
BatchRunner
   |
   v
JobRunner -> Executor -> Operations
```

Batchlaget skal orkestrere eksisterende operasjoner, ikke ha egne skjulte kopier av validator-/rapportkode.

## SIARD-kode som referanse

Før nye generiske komponenter lages, sjekk SIARD Workflow Manager. PREMIS er et konkret eksempel der SIARD eier referansemønsteret og Noark tilpasser objekt-/domeneinformasjon. Se `SHARED-DEVELOPMENT.md` for eierskap og portering.

### v0.3.2-a2/a3

- Direkte strukturvurdering: `app/structure_assessment_v031_a19.py`,
  `gui_qt/structure_assessment_v031_a19.py`, eksisterende
  `noark5_workflow/analysis/depot_annotations.py` (atomisk batch),
  `noark5_workflow/reporting/structure_assessment_projection_v031_a20.py`.
- Arkivdelens separate datoer og periode: `app/extraction_home_v031_a5.py`,
  `app/review_context_v031_a15.py`, Qt trinn 5–7,
  `noark5_workflow/reporting/period_assessment_a16.py` og
  `report_context_v031_a25.py`. Ingen ny perioderegistrering eller kontroll.
