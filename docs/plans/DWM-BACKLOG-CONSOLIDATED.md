# DWM: konsolidert funksjons- og utviklingsbacklog

## v0.3.3-a3 – rekursiv import, Qt og eksisterende livsløpshistorikk

| ID | Status / akseptansekriterium |
| --- | --- |
| DIAS-EPP-014 | Implementert: separat kilde per content/administrative_metadata/descriptive_metadata, rekursive mapper, drop av lokal fil-URL, opprett/fjern/flytt som før. Identiske uendrede eksisterende valg gjenbrukes, andre kollisjoner sperres atomisk. |
| DIAS-EPP-015 | Implementert: gjenkjenn ferdig AIC/IP og strukturert UUID-TAR; ikke pakk TAR i TAR. Ekstern kontroll beholdes; trygg eksplisitt utpakking for eventuell pakketil-ny-pakke-import er fremtidig, ikke utført av a3. |
| DIAS-EPP-016 | Implementert: manuell SIARD-rolle i utkast og visning, ingen automatisk verifisert original/derivasjon eller endret METS/PREMIS. |
| DIAS-EPP-017 | Implementert: DBPTK-headerklassifisering og valgfri organisert SWM-dokumentasjon. Behold SWM-referanseplassering som alternativ. |
| DIAS-LOG-005 | Implementert: eksplisitt DWM-historikkvalg for mottaks-/uttrekkssnapshot og overføringsforsøk, vis ID og dokumenterte operasjonstyper/status. Sperr flertydig ledger, ingen automatisk flerjobblogg eller påstand om utført AV. Ikke ny integrasjon eller normalisering. |
| DIAS-LOG-006 | Åpen: fullstendig identitetsbinding og hendelsesutvalg per arkivversjon, forlik av snapshot og nyere mottak, felles teknisk/depot TXT+JSON(L), generisk PREMIS og varig pakke-/EPP-kvittering. |
| DIAS-EPP-018 | Åpen: praktisk test med Windows Utforsker (flervalg, drop, store trær), max/min, dialog-eier, reell SIARD/Noark, Arkade 5-pakkekontroll og EPP-ingest. |

## v0.3.3-a2 – redigerbar pakkeplan, SWM og loggkontrakt

| ID | Status og krav |
| --- | --- |
| DIAS-EPP-008 | Implementert: eksplisitt manifest med virtuelle mål, flere filer, folder-in/folder-content, tomme mapper, fjerning/flytting og kildeopphav. Preview og motor bruker samme utvalg; nye filer ikke inkludert uten ny import. |
| DIAS-EPP-009 | Implementert: felles dialog fra selvstendig eller eksplisitt valgt jobb; kildevalg, valgt rapport og forslag fra Work/report og wf/logs. Ingen automatisk blanding av jobber, ingen rå flerjobblogger uten valg. Gammel GUI og operasjon beholdes. Praktisk rapportparitet og tydelig utvalgsrevisjon åpen. |
| DIAS-EPP-010 | Implementert: utkast v1 med UUID, jobbinding, metadata og absolutte kilde-/målreferanser, stat-snapshot, sperret endring/mangler ved pakking. Nytt filnavn ved lagring; senere portabel binding, versjonering og jobregister. Stat-snapshot er ikke SHA-attest. |
| DIAS-EPP-011 | Implementert: eksplisitt SWM-utvalg, to SIARD-versjoner og forslag til native dokumentasjon; fra valgt SIARD leses entydig dataOriginTimespan, tittel uendret. Ekstern LOB må inkluderes manuelt med intakte relative referanser; ingen automatisk behandling av PREMIS eller SIARD. |
| DIAS-EPP-012 | Implementert: ekstern ET/SWM referansekontroll med profilvarsler for katalogentries, manglende/avvikende XSD og loggaktør. Integritet, XSD mot pinnede skjema, referanser og EPP-loggsemantikk kontrolleres; full EPP-test og generell DIAS-/behandlings-PREMIS-validering åpen. |
| DIAS-EPP-013 | Åpen: native Windows, DPI, importrespons på meget store mapper, disk- og stasjonsbytte, ekstern LOB, faktiske Noark-rapporter, full test.bat og EPP-ingest (AIP-0). |
| DIAS-LOG-001 | Åpen: felles event-kontrakt fra mottak/AV/transfer til Work, kontroll og pakking; skill faktisk utført, eksternt rapportert, ikke utført, teknisk/faglig resultat. Behold native manifest/CSV, samme event-ID ved speiling/eksport. |
| DIAS-LOG-002 | Åpen: to logiske nivå (teknisk detalj, varig depot), TXT og JSON(L) som projeksjoner; jobb-/uttrekksavgrensning, ingen automatisk arkivering av felles flerjobblogg. Test syntetiske krysskommune-markører. |
| DIAS-LOG-003 | Åpen: formatagnostisk PREMIS, korrekt objektfixity og relasjoner, kanoniske ID-er, tidligere agent/versjon uendret ved regenerering; eksternt behandlings-PREMIS bevares uendret. Ikke bland EPP 10000/20000 og PREMIS-hendelsestyper. |
| DIAS-LOG-004 | Åpen: holdbar pakkehendelse/kvittering utenfor forseglet TAR, lokalt verifisert ≠ faktisk EPP-ingest. Senere sentral integrasjon med stabile ID-er, idempotent import, offline kø, utvalg og tilgang. |

Konkret SWM 1.5.6-pakke: 17 METS/16 PREMIS filreferanser verifisert.
DWM med samme 15 payloadfiler: 20/19/18 inkl. genererte filer. Ingen
påstand om EPP-mottak. Faktisk SWM-behandlings-PREMIS har mulig
original/konvertert hashforveksling; ekstern pakkeintegritet er ikke
faglig validering av behandlingshistorikk.

## v0.3.3-a1 – DIAS SIP/AIC og selvstendig pakking

| ID | Status og krav |
| --- | --- |
| DIAS-EPP-001 | Implementert: ET-Producer EPP-profil (info.xml, mets.xml, premis.xml, to log.xml, 16 metadatafelt/12 agent/3 altRecordID), korrekt IP og AIC. EPP 2.8 kilde er indikasjon, ikke installasjonsbekreftelse. |
| DIAS-EPP-002 | Implementert: pin original METS/PREMIS/XLink, offline XSD, numeriske EPP-hendelser separat; full referanse-/SHA-/størrelseskontroll før publisering. info.xml testet mot ET METS, ikke ukjent EPP-info.xsd. |
| DIAS-EPP-003 | Implementert: kildeuavhengig Qt-dialog på Bevaring, tre valgte mapper, import av ET-felt, eksakt lokal brukerprofil. Eksisterende Noark-operasjon gjenbruker motor. Ingen automatisk jobbtilordning/ny kontroll. |
| DIAS-EPP-004 | Implementert: eksplisitt utdata, kollisjoner og lenker/reparse sperres, tomme mapper beholdes, kansellering og staging før rename. Storfil-/kapasitetsakseptanse på Windows gjenstår. |
| DIAS-EPP-005 | Åpen: autentisk SWM-output, eventuelle ETP/ETA-varianter, faktisk EPP-konfigurasjon og vellykket SIP → AIP-0 i testdepot. Reell ingest er ikke syntetisk test. |
| DIAS-EPP-006 | Åpen: senere jobbregister/gjenopptakelse, eksplisitt tidligere Work-gjenbruk, alle 47 metadatafelt og ev. andre profiler, separat valideringsdialog for eksisterende pakke. |
| DIAS-EPP-007 | Åpen: dokumentert bevaringsbeslutning for original/arkivversjon/DIP, AIC/AIP-generasjoner, teknisk versus faglig status. Ingen automatisk kassasjon/konvertering. |

## v0.3.2 – sluttversjon og gjenstående akseptanse

Samlet a1–a35 på main; siste alpha-test 6700/6549/0/151
(kjørt/bestått/feil/hoppet over). Full sluttversjonstest gjenstår.
Tidligere ID-er og historiske statusoppføringer beholdes; avkryss ikke
praktisk akseptanse ut fra automatisert test eller versjonsbytte.

| Område | Status og videre krav |
| --- | --- |
| Release | Klargjort v0.3.2, uten alpha; ordinær releaseport og Windows test.bat før publisering. |
| RAP / faglig rapport | Implementert i a1–a35: felles rapportmotor, profiler, standard-/brevmaler, ressursbinding og hovedvurdering. Åpen ende-til-ende-akseptanse med faktiske formater og leveranser; øvrige R-moduler som tidligere dokumentert. |
| QA / vurderinger | Individuell/felles merknad, redaksjonell retting, konfliktvarsel og historikk implementert; verifiser eksport, revisjon og eksakte medlemskap i reelle Work. |
| GUI-244–247 / QA-035 | Uavhengig 5/6 og kontekstinnsyn implementert. Praktisk toskjerm-/DPI-test, stor XML, delgrupper og rapport/historikk fortsatt åpne. |
| Work / identitet | Verifiser migrering av lokal brukerprofil, portabel stasjonsbinding, tilgangsdiagnose, eksplisitt reparasjon og gjenbruk av attestert evidens. |
| Nye behov | Videre skalering av kontekstanalyse, avgrenset ekstern evidens, rapportmoduler, flerbruker og øvrige oppgaver prioriteres etter release. |

## v0.3.2-a35 – uavhengig innsyn og kontekstbasert vurdering

| ID | Status og krav |
| --- | --- |
| GUI-244 | Implementert: steg 6 er eget vindu, 5 forblir operativt, valg av jobb/Work låses eller avvises ved endring. Separate eiermodale dialoger og samme gjennomgang ved gjenåpning; oppdater steg 5 ved lagring/retur. |
| GUI-245 | Implementert: steg 5 periode-/årsinnsyn med gjenbrukte diagrammer/matrise og arkivdelvalg, separat objekt-/XML-innsyn når 6 er åpen. Praktisk toskjermstest gjenstår. |
| GUI-246 | Implementert: A48 struktur-søk på element, verdi, M-ID og eksakt objekt-ID, kombinerte filtre, sidevis og eksakt nodekontekst. Original og verifisert kilde uendret. |
| GUI-247 | Implementert: beskrivende kontekstanalyse på attestert KS-funn-ID og objekt-ID; registrerte roller holdes atskilt, null/multiple/flertydig eksplisitt. Oppsummer kildeposter, unike objekter, mapper og registreringer. |
| QA-035 | Implementert: velg delgruppe, forhåndsvis inntil 100 uvurderte direkte kildeposter, gjenbruk A13 writer og felles merknad, kontroller igjen ved lagring. Ikke implicit Arkade-sammendrag eller tidligere vurderte. |
| QA-036 | Åpen: reelt stort uttrekk, native Windows/to skjermer, måling av ressursbruk, større grupper enn 1000 kildeposter, aggregerte funn uten eksakt objekt-ID. |

## v0.3.2-a34 – kontekst og stabil arbeidsflate

| ID | Status og krav |
| --- | --- |
| GUI-239 | Implementert: dobbeltklikk på ni hovedtall i steg 6 åpner eksisterende objekt-/filspesialist i samme omfang; eksakt arkivdel-ID der den finnes. Behold rad ved retur. |
| GUI-240 | Implementert: standardverdifunn grupperes per M-ID, separate referanseversjoner og ekstra verdier med lagrede antall; teknisk kildeinfo egen fane. Registerreferanse merkes når ikke lagret. |
| GUI-241 | Implementert: eksakt katalog-/XSD-kontekst som forslag, velg nivå/feltsti ved flere; forekomst → eierobjekt med XML-attest, eierlinje og system-ID. |
| GUI-242 | Implementert: alle fysiske filer sidevis i A29; eksakt dokumentobjekt når verifisert, A52 verifisert kopi på eksplisitt kommando. Ingen implisitt utkopiering. |
| GUI-243 | Implementert: aktuelt filnavn avkortes på fast linje; tom linje beholdes. Guidet native geometri kontrollerer polert layoutminimum; fast steg 6-footer. |
| QA-034 | Nye tester for ni ruter, 11 sammenligninger/5 M-ID, eksakte kontekster, duplikate ID-er, filside og stabil Qt-linje. Windows/native og reelle uttrekk gjenstår. |

## v0.3.2-a33 – redaksjonell retting

| ID | Status og krav |
| --- | --- |
| GUI-236 | Implementert: Rediger individuell merknad i steg 6; behold eksisterende faglige vurderingshendelse, logg kun tekstkorreksjon. |
| GUI-237 | Implementert: Rediger samlet merknad, separat fra Revurder samlet faglig. Én atomisk korreksjon med eksakte gjeldende medlemmer; ikke endre individuelt revurderte eller uvurderte. |
| GUI-238 | Implementert: depoteditor har eget tekstkorreksjonsvalg for ingress/hovedtekst, arkivdel for begrunnelse; vis separat teksthistorikk. Ingen endring av vedtak, status eller ansvarlig. |
| RAP-176 | Implementert: gjeldende tekst projiseres i rapportene, tidligere tekst forblir intern logg; tekstendring inngår i frosset revisjon. |
| QA-033 | Tre rapporterte a32-sperrer korrigert; nye regresjoner dekker historikk, aktør, status, medlemskap, atomisitet, utdatert tekst og rapportgrunnlag. Full native Qt og Windows test.bat gjenstår. |

## v0.3.2-a32 – frikoblet depoteditor og kildeinnsyn

| ID | Status og krav |
| --- | --- |
| GUI-231 | Implementert for steg 5/7: selvstendig depoteditor, eksakt omfang, kladdbekreftelse, eiermodal navigasjon og kontroll av utdatert beslutning. Windows/to skjermer og øvrige innganger gjenstår. |
| GUI-232 | Implementert: rediger tidligere samlet merknad fra gruppe/enkeltfunn, eksakt pulje, forhåndsvisning, gjeldende medlemskap, historikk og kontroll mot endringer under redigering. |
| GUI-233 | Implementert: dobbeltklikk/Enter på gruppetabell eller enkeltfunn, eksplisitt medlem ved flere treff, gjenbruk kilde/XML/objekt/M-ID/PUID. |
| GUI-234 | Implementert: standardverdioppsummering som lagrede sammenligninger per test, M-ID, versjon og verdi/antall; nøyaktig verdioppslag i eksisterende metadataindeks når feltkobling er sikker. |
| GUI-235 | Implementert: Arkade-oppsummering med eksplisitte kontroll-ID-er og lagrede importkoblinger; sidevis valgt KS-indeks, ikke automatisk dekning. |
| QA-032 | Gjenstår: native Qt, skjermbytte og DPI, ekte Work med brukerens 11 standardkontroller og full Windows test.bat. |

## v0.3.2-a31 – workshop og uttrekksvurdering

| ID | Status og krav |
| --- | --- |
| RAP-171 | Implementert: eksisterende depotregister har valgfri ingress og hovedtekst (reason), prefill av gjeldende eksakte vurdering, eksplisitt ny historikkpost uten migrering av gamle tekster. |
| RAP-172 | Implementert: per-rapport ingress ja/nei og hovedtekst øverst/senere/utelatt; projiser før generering av alle faglige filer. Status/formelle vilkår beholdes, valg i manifest med avtrykk. |
| RAP-173 | Implementert: topptekst før dokumentinnhold/TOC og på brev-/sammendragsforside. Full hovedtekst kan plasseres senere eller utelates. HTML/PDF/DOCX-syntetisk verifikasjon. |
| RAP-174 | Implementert: mulig beslutningsmotstrid i ingress eller hovedtekst varsles i dialog, rapportvalg og valgt rapport, også om teksten utelates; ingen automatisk endring eller godkjenning. Workshop avklart: vis lagret valgt vurdering med tydelig konfliktvarsel, ikke skjul den. |
| RAP-175 | Gjenstår: praktisk faglig/visuell akseptanse i Writer/Word/Windows, eventuell profilstandard for tekstvalg; praktisk verifiser konfliktvarsel. |
| GUI-227 | Implementert: direkte synlig hovedstatus og vis hovedvurdering i trinn 7; rull til eksakt heluttrekksrad også ved sortering/kolonnevalg. Ingen arvet depotvurdering på arkivdel. |
| GUI-228 | Implementert: responsiv innholdsbasert kolonnebredde i trinn 7 og rapportvalg, adaptive panelproporsjoner og reset, manuelt skille beholdes fra a31; kun eksplisitte drag lagrer bredder. |
| GUI-229 | Implementert: Ingen sikker arkivdeltilordning, «Ikke aktuelt» for slik funngruppe, «Ikke registrert for arkivdelen» ved manglende direkte vurdering, kort Akseptabelt avvik. |
| GUI-230 | Implementert: sperrede fagregistreringer forklares med lagret sperreårsak og råd om kontroll av grunnlag; valgsperre og historikk uendret. Native Qt/Windows-test gjenstår. |

## v0.3.2-a30 – QA-01 / GUI-012: fast arbeidsflate i steg 6

| ID | Status og krav |
| --- | --- |
| GUI-224 | Implementert: unnta review-rollen fra den dialogomfattende scroll-reserven; de to eksisterende faglige fanesidene kan rulle separat. Øvrige dialoger beholder reserve. |
| GUI-225 | Implementert: eksisterende bunnhandlinger i responsivt bunnfelt; gjenbruk AnnualControlLayout for linjebryting, navigasjonsknappene høyrejusteres, skjulte handlinger bruker ikke plass. Ingen endring av callback, faglig status eller Work. |
| GUI-226 | Akseptanse gjenstår: faktisk PySide6/Windows i begge arbeidsveier, normal/maksimert og redusert størrelse, DPI/skrift, mange rader, fanebytte, tilbake til trinn 5/7 og full test.bat. A29s rapportakseptanse videreføres. |

## v0.3.2-a29 – faglig og visuell sluttkontroll

| ID | Status og krav |
| --- | --- |
| RAP-166 | Implementert: brevforside med egne valgfrie avtale-/pakke-/journalfelt og faktisk mottaksdato; forslag kun fra valgt Work for avtale og pakkenummer. Ingen inferens. |
| RAP-167 | Implementert: vurdering før omfang; faktisk antall tekniske kildeposter og A–D, komplett register. Utkaststatus og detaljrapport beholdes. Standard og kort sammendrag fortsatt tilgjengelig. |
| RAP-168 | Implementert: frosset jobbspesifikk brevfeltverdi og SHA-256, verifikasjon og avvisning av brevfelt for annen mal. Korrekt faglig PDF-emne. |
| RAP-169 | Delvis akseptert: sammenligning med manuelle produksjons-/HIST-brev og generering fra ekte lagret Work; reelle tilhørende Work/SIARD, brukerens faglige kontroll, Windows og Word/Writer gjenstår. |
| RAP-170 | Senere: Word-malimport og adressering/journalintegrasjon, eksplisitt ferdigstilling/signering; ingen mottakerstyring av innhold, ingen automatisk godkjenning. |


## v0.3.2-a28 – leveransekontekst

| ID | Status og krav |
| --- | --- |
| RAP-161 | Implementert: registrer kildebase, migrering/metode/aktør/dato/kilde, relaterte uttrekk med type/identitet/retning/kilde, dokumentversjonsroller med beskrivelse/kilde. Ingen faktagjetting. |
| RAP-162 | Implementert: Work-UID/depotrevisjon, utførende og dato, atomisk lagring med kontroll av forventet innhold. Tidligere kontrollrevisjon må bekreftes på nytt; ingen automatisk skriving eller endring av Source. |
| RAP-163 | Implementert: rapportvalg uavhengig av standardomfang/LEGO; R08/R09/R15 i eksisterende rekkefølge og felles formater. Ukjent markeres, ingen nye tellinger eller vedtak. |
| RAP-164 | Implementert: a26-felt for kildebase, metode/aktør/dato, entydige relaterte ID-er og registrerte dokumentversjonsroller; inkluder bare valgt kontekst. Frys kontekst/avtrykk og sperr eksport ved endring. |
| RAP-165 | Gjenstår: praktisk Qt/Windows og a29 faglig/visuell akseptanse; senere strukturert innleveringsimport, verifiserte koblinger på tvers av jobbliste/server og faktisk dokumentversjonsanalyse etter særskilt behov. |

## v0.3.2-a27 – profilbundet rapportoppsett

| ID | Status og krav |
| --- | --- |
| RAP-155 | Implementert: eksisterende depotbygger, ni grupper av R-moduler, standardrekkefølge eller eksplisitt ordnet gruppevalg; identitet/utkast/samlet vurdering står fast, komplett register og vedlegg beholdes. |
| RAP-156 | Implementert: flytt faktisk genererte kapitler og tilhørende tekster før felles HTML/PDF/DOCX/ODT-produksjon; ikke splitt tabeller eller lag nye data for R08/R09. |
| RAP-157 | Implementert: ordnet eksakt tekstrevisjonsbinding i depotvariant og egen portabel rapportprofil. Manglende/avvikende ressurs skal importeres eller fjernes eksplisitt. Ingen automatisk siste revisjon; a26-bekreftelse beholdes. |
| RAP-158 | Implementert: per-profil og per-rapport standard, kort sammendrag og faglig brevutkast med emne og samme lagrede status/vurdering, etterfulgt av full detaljrapport og valgte vedlegg. Ingen faktisk Word-malimport, adressering eller journalføring. |
| RAP-159 | Implementert: frosset layout, avtrykk og konsistenskontroll mot faktisk valgt tekstrevisjonsgrunnlag/profil/mal; eldre pakker og standardomfang beholdes. |
| RAP-160 | Gjenstår: native Qt/Windows, reelle brukerprofiler på flere klienter, faktisk dokumentvisning og kuratert brevtekst. Sammenlign manuelle brev og avklar evt. Word-malimport/adressering i a29. |

## v0.3.2-a26 – dynamiske felt og forslag

| ID | Status og krav |
| --- | --- |
| RAP-149 | Implementert: tillatte identitets-/system-/rapportfelt og lagret teknisk status. Eksakt kilde og verdi per forslag; ingen verdisubstitusjon ved manglende grunnlag eller uverifisert Arkade-fallback. |
| RAP-150 | Implementert: valgfri enkel deklarativ regel per immutable ressursrevisjon, fire operatorer, eksakt sammenligning. Ingen kjørbar kode; lik/ulik på manglende felt er uavklart. |
| RAP-151 | Implementert: eksplisitt bekreft/utelat per forslag med redigering av treff; uavklart/ikke treff sperrer inkludering. Avbryt stopper rapportgenerering. Standardtekst er ikke faglig registrering eller vedtak. |
| RAP-152 | Implementert: frosset ressurs, feltkilder/verdier, forslag, regelutfall og bekreftet tekst med avtrykk og jobb-/katalog-/rapportbinding. Utelatt ressurs beholder kun ID/revisjon/avtrykk/utfall, ikke sin tekst eller kildeverdier. |
| RAP-153 | Gjenstår: native Qt, Windows test.bat, Word/Writer, reelle standardtekster og behov for videre regler/felt; ingen automatisk regelutvidelse til normative beslutninger. |
| RAP-154 | a27 levert: se RAP-155–159, gruppebasert rekkefølge, eksakte tekstbindinger og fast brevstruktur. |

## v0.3.2-a25 – ressursregister og ren sammendragsrapport

| ID | Status og krav |
| --- | --- |
| RAP-143 | Implementert: portable profiltype report-text, stabil ressurs-ID og uforanderlig revisjon, eier, språk, kategori, R-modul, tekst og deklarerte tillatte felt. Lokal lagring i samme per-Windows-bruker DWM-root. Eksakt import/eksport og ny revisjon uten overskriving. |
| RAP-144 | Implementert: forvalt og velg eksplisitte revisjoner fra eksisterende rapportdialog. Statisk tekst gjengis bokstavelig, med ressursidentitet/revisjon og SHA-256 i manifest. Tilpasset tekst er ikke teknisk evidens eller et vedtak; dynamiske felt håndteres med bekreftelse fra a26 (RAP-149–152). |
| RAP-145 | Implementert: standardomfang Enkel/Medium/Full med samme profilnøkler og innhold. Skjul LEGO-moduler inntil bruker vil tilpasse. Skjuling endrer ikke eksisterende valg. |
| RAP-146 | Implementert: valgfri fast kort sammendragsforside med leveranse, aktører, dato, lagret teknisk status og valgt vurdering; deretter eksisterende faglig grunnlag og valgte vedlegg. Ingen mottakerstyring, ny beslutning eller ny rapportmotor. |
| RAP-147 | Gjenstår: native Qt/Windows, Word/Writer-paginering, test.bat; kuratert felles standardtekstsamling fra manuelle rapporter. |
| RAP-148 | a26 levert felt/regler/bekreftelse; a27 levert profilbinding og faste maler; Word-malimport avklares senere. Behold standardomfang uavhengig av LEGO-tilpasning. |

## v0.3.2-a24–a29 – innhold og rapportdesign

| ID | Status og krav |
| --- | --- |
| RAP-135 | Implementert: vedlegg A–D avledes fra genererte HTML-sider, E fra uavhengige formatvalg. Felles oversikt i hoved-HTML og dokumenter, lesbare filvalg i forhåndsvisning, additivt manifestfelt og verifikasjon. Tidligere rapportrevisjoner uendret. |
| RAP-136 | Kartlagt: R01–R22 mot eksisterende kildegrunnlag, LEGO-moduler og åpne felt (se REPORT-OUTPUT). R02/R03/R21/R22 må beholde identitet/status/komplett register/manifest. |
| RAP-137 | a25 levert grunnregister og statisk tekstvalg (RAP-143/144). Dynamisk utfylling levert i a26; kuraterte felles ressurser følger senere; eksisterende systemprofiler beholdes. |
| RAP-138 | a26 implementert i RAP-149–152; utvidet regel-/feltbehov avklares etter praktisk akseptanse. |
| RAP-139 | a27 planlagt: utvid eksisterende LEGO-bygger og rapportprofiler med R-moduler, vis avhengigheter, juster rekkefølge og frys profil/tekstversjon/verdier/valg i manifest; fortsett én innholdsstyrt utgang. |
| RAP-140 | a28 implementert: eksplisitte relasjoner mellom Noark-produksjon/HIST, migrering, SIARD og tilhørende dokumentversjoner. Se RAP-161–165; ukjente fakta markeres. |
| RAP-141 | a29 planlagt: sammenlign faktisk HTML/PDF/DOCX/ODT med faglig gjennomgåtte manuelle brev/rapporter; regresjonsmatrise for LEGO, tekster, manglende/konfliktende grunnlag, format og separat teknisk/faglig/formell status. |
| RAP-142 | Gjenstår: native Windows-visning av vedlegg A–E, faktisk utskrift, Word-TOC/F9 og Writer, test.bat, kontroll av reelle standardtekster/rapporter. |

## v0.3.2-a23 – rapportopprydding

| ID | Status og krav |
| --- | --- |
| RAP-131 | Implementert: ODT-verifikasjon fra stabile ZIP-bytes, Windows-konsollstarter dersom tilgjengelig, avgrenset ventetid for privat Writer-profil. Reell konverteringsfeil/avbrudd beholdes. |
| RAP-132 | Implementert: eksakt privat mappe, begrenset retry ved midlertidige Windows-låser, lokal utsatt journal med fysisk identitet og ny bakgrunnsopprydding ved oppstart. Ingen skanning av rapportmål. |
| RAP-133 | Implementert: ferdig verifisert rapport og atomisk publisering uavhengig av opprydding; behold byteidentisk publisert pakke selv ved vedvarende lås. Vis eventuell utsatt opprydding. |
| RAP-134 | Gjenstår: native Windows-akseptanse av WinError 145, gjentatte ODT-eksporter, avbrudd og omstart etter vedvarende lås; full test.bat. |

## v0.3.2-a22 – identitet og flerbrukerarkitektur

| ID | Status og krav |
| --- | --- |
| USER-01 | Implementert: obligatorisk profilport ved aktiv Qt-start, også safe mode, etter per-bruker migrering men før API, hovedvindu, jobbliste og kjøring. Gjenbruk profilredigering, valider fem felt, verifiser lagring, avbrudd stopper start. |
| USER-02 | Implementert: eldre profiler uten begge organisasjonsfelt kompletteres med eksisterende bruker-ID; delvis profil kan leses; ugyldig eksisterende profil avvises uten overskriving; atomisk profillagring. |
| USER-03 | Gjenstår: praktisk Windows-akseptanse ved ny Windows-konto og oppgradering, avbrudd, lagringsfeil og safe mode; full test.bat. |
| USER-04 | Senere: register for flere DWM-identiteter per Windows-konto og migrering av eksisterende profil uten ny bruker-ID. Velg/bytt aktiv identitet eksplisitt; vis aktiv bruker. Avklar delte klientinnstillinger vs brukerpreferanser, ikke bland Windows-identitet med DWM-identitet. |
| USER-05 | Senere: bruk eksisterende IdentityProvider-kontrakt og transportnøytral UserIdentity; frys bestiller/utførende per jobb og handling, beskytt historisk identitet ved brukerbytte. Bytte må ikke endre pågående kjøring, attestasjon, rapportforhåndsvisning eller tidligere PREMIS/logger. |
| USER-06 | Senere: serverbasert identitetsprovider, autentisering/autorisasjon per sesjon og rolle, valider bestiller server-side; RemoteExecutor og kø gjenbruker kjøregrensen. Skill innlogget aktør fra serverens tjenestekonto; ikke stol på klientpåstått bruker-ID. |
| USER-07 | Senere: klient/server-akseptanse med to samtidige brukere, separate rettigheter og innstillinger, kø/avbrudd/gjenopptak, revisjon og uforanderlig historikk. Ingen parallell forretningslogikk i frontend og backend. |

## v0.3.2-a21 – rapportkontekst og vinduspolicy

| ID | Status og krav |
| --- | --- |
| RAP-126 | Implementert: les valgt jobbs importerte Work-metadata; arkivskaper/-eier, depot, system, versjon og innleveringsinformasjon. Ingen ny import/kontroll ved åpning. Kontroller tvetydige roller; ingen produsent som arkivskaper. |
| RAP-127 | Implementert: lokal brukerprofil med navn, brukernavn, e-post, organisasjon og kortnavn; utførende fra profilen; behold eksisterende bruker-ID. Vis avvik mellom leveranse, brukerorganisasjon og valgt depotprofil; eksplisitt bekreftelse. |
| RAP-128 | Implementert: standard `repository_operations/report` parallelt med `dwm`, opprettes ved generering etter målvalidering; ingen endring av øvrige Source/Work/AIP-sperrer. r02: normaliser ekvivalente stiformer før sammenligning; ny regresjon. |
| RAP-129 | Implementert: importer DWM-systemregister til eksisterende profilregister. Entydig treff eller uttrykkelig jobbkobling. Lokal historie er ikke del av gjenbruksprofil. Metadataavtrykk verifiseres før generering og publisering. |
| GUI-221 | Implementert: alle modale Qt-dialoger over faktisk kallende vindu på samme skjerm; nestede meldinger, bekreftelser og filvalg; ikke globalt øverst. Behold uavhengige ikke-modale arbeidsvinduer. |
| GUI-222 | Implementert: uavhengig størrelse i steg 6/7; infofelt i steg 7 høyre/nederst med lokal preferanse og separate justerbare fordelinger. |
| RAP-130 | Gjenstår: konkret sentralt registerformat, standardisert lokal systemhistorikk ved innlevering og konfigurerbart navn på rapportmappe. |
| GUI-223 | Gjenstår: native Windows/Qt-akseptanse på flere skjermstørrelser, inkludert alle rapportdialoger og full test.bat. |

## v0.3.2-a20 – innholdsstyrte rapporter

| ID | Status og krav |
| --- | --- |
| RAP-119 | Implementert: ett faglig rapportprodukt; ingen mottakervelger; arkivskaper, arkiveier, arkivdepot og utførende som kontekst. |
| RAP-120 | Implementert: én faglig avkrysning i vurderingsflatene; historisk union uten automatisk endring av Work-data. |
| RAP-121 | Implementert: tre nye depotprofilvarianter, LEGO-valg frosset som effektiv presentasjon; gamle a11/a12-varianter lesbare, konflikt krever uttrykkelig kopiering. |
| RAP-122 | Implementert: HTML obligatorisk, uavhengige synlige PDF/DOCX/ODT-valg; E avhenger av valgt format; Writer bare nødvendig for ODT. |
| RAP-123 | Implementert: ett manifest og register, lenker og eksakt frosset eksport; behold eksisterende kontroll av revisjon og publisering. |
| RAP-124 | a20-r02: tre rapportregresjoner fra Windows-testen rettet. Ny full test.bat og praktisk akseptanse (begge klienter, reelt rapportgrunnlag, formatmatrise, alle profiler) gjenstår. |
| RAP-125 | Senere: samordne portabel LibreOffice og kall med SIARD Workflow Manager. |

Tidligere mottakerkrav er erstattet av RAP-119–124 for aktiv rapportflyt.
Eldre pakker og lagrede vurderinger skal fortsatt kunne leses.

## v0.3.2-a19 – vedvarende stasjonsvalg

| ID | Status og krav |
| --- | --- |
| PORT-27 | Implementert: lokalt valg per absolutt jobblistesti og referansesignatur, husk eller bekreft én åpning; aldri automatisk opprett Windows-alias. |
| PORT-28 | Implementert: verifiser på nytt med eksisterende oppdagelse; endret kandidat eller Work-referanse krever ny bekreftelse, manglende/tvetydig kandidat brukes ikke. |
| PORT-29 | Implementert: slett lokal preferanse fra Eksisterende jobber; atomisk lagring i kanonisk AppData og tydelig feilmelding ved skrivefeil. |
| PORT-30 | Akseptanse gjenstår: native Qt/Windows, omstart, åpning via nylig brukt/startup, kollegas klient, full test.bat. |

## v0.3.2-a18 – Work-tilgang og visuell resultatstatus

| ID | Status og krav |
| --- | --- |
| PORT-22 | Implementert på nytt: a17-r02 eierrelativ plassering, normal størrelse, skjermgrense og fokusretur; manglet i pushet a17. |
| PORT-23 | Implementert: grønt resultat kun ved komplett, positiv ordinær lesekontroll, historiske lesbare rader merkes med hake, aktivt antall vises separat. Før/etter-tall fra samme dialogøkt. |
| PORT-24 | Implementert: restavvik og ukjent dekning rød/gul; UAC-kode 0 eller tom plan er ikke bevis for ordinær tilgang. Planstatus separat. |
| PORT-25 | Praktisk a17: 4 observerte avvik, 7 planobjekter, UAC/ACL/innholdskontroll bekreftet i dialog, 259/259 ordinært lesbare. a18-native visuell akseptanse, 7-Zip og kollegas konto gjenstår. |
| PORT-26 | Planlagt: lesbar norsk DACL og varsel om bred tilgang; vurder felles visuell stil i separat UAC-hjelper uten å gjøre den avhengig av ordinær brukers Qt-installasjon. |

## v0.3.2-a17 – kontinuitet i Work-tilgang

| ID | Status og krav |
| --- | --- |
| PORT-18 | Implementert: ordinær avviksliste beholdes i reparasjonsdialog; egen planstatus per rad, strukturert sperre med omfang og feilobjekt. Fire observasjoner og to sperrer telles separat. |
| PORT-19 | Implementert: UAC-hjelper får kun lokal visningskontekst; ingen autorisasjon fra snapshot; stor liste beholdes i ordinær dialog. Ingen ACL-endring uten gjeldende avgrenset plan og egen bekreftelse. |
| PORT-20 | Implementert: ny ordinær lesekontroll sporer tidligere stier og nye avvik, ikke verifisert ved manglende positiv lesing eller objekttypeavvik. Ingen ny uttrekkskjøring. |
| PORT-21 | Praktisk a16 viste 4 avvik / 2 sperrer. Native a17 Qt, UAC, eventuell reparasjon, tilgang fra kollegas konto og pakking gjenstår. |

## v0.3.2-a16 – Work-tilgangsdialog

| ID | Status og krav |
| --- | --- |
| PORT-15 | Implementert: tabell med status, objekttype, navn, relativ sti, fullverdi/valgdetalj, sortering med stabil identitet, lokal kolonne- og dialogpreferanse, Lukk og ny lesekontroll. |
| PORT-16 | Implementert: separat undersøkelsesgruppe, plan med forslag/ingen endring/sperre og DACL-forelder i detaljfelt; ukjent type ved mislykket stat sperrer individuell filreparasjon. UAC- og ACL-kontrakt uendret. |
| PORT-17 | Praktisk observert a15: 252/256 lesbare, alle fire rapporterte tilgangsavvik identifisert, ingen ACL-endringer. Native a16 sortering, layout og faktisk UAC/reparasjon/kollegatilgang gjenstår. |

## v0.3.2-a15 – generell Work-tilgang

| ID | Status og krav |
| --- | --- |
| PORT-09 | Implementert: lesende tilgjengelighetsinventar ved første åpning per klientøkt/rotidentitet, flytting, gjenhenting, klargjøring; lett ved gjentakelse. Ingen automatisk reparasjon. |
| PORT-10 | Implementert: full Work-kontroll på forespørsel, Win32 lesetest, skille ERROR_ACCESS_DENIED, sharing/lock, manglende kjent publikasjonsfil, lenke og I/O-feil. Oppgi ufullstendig dekning ved grenser eller utilgjengelige undermapper. |
| PORT-11 | Implementert: a14 reparasjon av kjente publikasjonssett og uttrykkelig valgt ordinær fil i Work-undermappe; frosset plan, DACL-backup, samme bytes, ingen statusendring. Andre mapper krever særskilt policy. |
| PORT-12 | Implementert: separat interaktiv administratoroperasjon via Windows runas og ny bekreftelse; ingen privilegieheving ved automatisk lesekontroll, fillås eller integritetsfeil. Retur til kontroll med ordinær token; native UAC/alternativ konto og avbrutt UAC gjenstår. |
| PORT-13 | Implementert: lesekontroll og målmappe-probe før rapportgenerering/eksport i eksisterende arbeidsflyt; avslag før eksport, eksisterende manifest-/mottakerkontroller beholdt. Norsk stasjonsbekreftelse. |
| PORT-14 | Akseptanse: 19/19 på flyttet USB observert i a14.3; Windows NTFS-tilgangsnekt observert. Native a15 kontroll, UAC, skjerming, pakking og kollegas lesetilgang gjenstår. Opprettelse og rapporttest med vanlig bruker samt avbrudd/feil uten omkjøring. |

## v0.3.2-a14 – portabel lagret jobb og Work-tilgang

| ID | Status og krav |
| --- | --- |
| PORT-01 | Oppdag v5 Work på aktuell bokstav, kontroller alle UID-er og relative Work-/Source-stier. |
| PORT-02 | Bruk faktisk stasjon direkte etter bekreftelse; behold jobbstatus og historisk evidens. Ingen Windows-alias nødvendig. |
| PORT-03 | Gammel bokstav kan være opptatt/reservert. Preferer verifisert stasjon som jobblisten ble åpnet fra; flere alternative røtter uten entydig treff sperres. |
| PORT-04 | A260/avleveringskontroll ny staging med arv fra Work-forelder på Windows. Ingen automatisk ACL-reset. |
| PORT-05 | Jobblokasjon brukes i aktive XML-/Siegfried-/A29-/objektindeks- og rapportbindinger; ikke endre hasher eller jobbrevisjoner. |
| PORT-06 | Åpen native akseptanse: to klienter, USB/nettverk, opptatt gammel bokstav, rapporter og vurderinger, re-lagring og ny flytting, pakking og ACL-reparasjon. Bredere historisk audit og flyttet mappestruktur gjenstår. |
| PORT-07 | Implementert r03: eksplisitt kontroll/reparasjon av eksisterende publiserte A260-eksportmapper og tre avleveringsfiler, UID/Source-grense, reparse-/hardlink-sperre, frosset ACL/hash-plan, bekreftet forelderarv, lokal DACL-backup og journal før endring. Ingen rekursiv reset, eierskifte, nye ACE-grupper eller omkjøring. Syntetiske tester bestått. |
| PORT-08 | Åpen akseptanse: native ACL-test/GUI, opprinnelig bruker og kollega, IT-godkjent forelderpolicy og komplett pakking; originalmanifest og hashkontroll. Delvis feil, manglende rettighet, andre Work-familier, nettverks-/ikke-NTFS-filsystem og gjenoppretting fra lokal DACL-backup må vurderes særskilt. |

## v0.3.2-a13 – én datamappe

| ID | Status og krav |
| --- | --- |
| DATA-01 | Implementert: samordnet per-bruker datarot, alle kartlagte lokale persistensinnganger. |
| DATA-02 | Implementert: restartbar migrering med byteoriginaler, SHA-256, journal og konfliktbevaring; ingen migrering av Source eller Work. |
| DATA-03 | Implementert: gjenbruk depot- og rapportprofilregistre med kolliderende navngitte profiler som separate kopier, logoer, maler og standardtekster, Qt-systemprofiler. |
| DATA-04 | Implementert: repo-lokal config kopieres til dataroten, Qt-innstillinger til INI i dataroten, gamle registry-verdier beholdes som inaktive. |
| DATA-05 | Implementert: Setup – Generelt viser datamappen, åpne-knapp og lokal migreringsstatus. |
| DATA-06 | Syntetisk testet: konflikter, avbrudd, idempotens, sikkerhetsgrenser og isolering. Windows Native, faktisk klientdata, Qt-registry og profilakseptanse gjenstår. |
| DATA-07 | Åpen: kontrollert håndtering av låst eller annen fysisk disk/redirected roaming-mappe, konfliktgjenoppretting i GUI, samlet ressursregister. |

Se [USER-DATA](../storage/USER-DATA.md) for nøyaktige regler. Utestående RAP-krav beholdes.

## v0.3.2-a12 – depotprofil, ingress og faktisk rapportkomposisjon

| ID | Status og krav |
| --- | --- |
| RAP-100 | Implementert: Default låst i rapportprosess; egne depotprofiler i eksisterende profilregister. |
| RAP-101 | Implementert: Enkel/Medium/Full per KS, depot og intern rapportpakke. |
| RAP-102 | Implementert: to rasterlogoer, bred førsteside og kompakt videre, behold proporsjoner. Fallback til tilgjengelig logo. |
| RAP-103 | Implementert: depotprofilforvaltning og snarvei fra rapport, visuell logokontroll. |
| RAP-104 | Implementert: isolerte, ordnede ingressmoduler og fast rapport-/teknisk status. |
| RAP-105 | Implementert: separate hovedmoduler, detaljmoduler og vedlegg A–D; obligatoriske registre og manifest beholdes. |
| RAP-106 | Implementert: kontrollert terminologi og standard ingress; ingen endring av faglig status/vedtak. Lokal ordlyd og ansvarstekster må faglig godkjennes. |
| RAP-107 | Implementert: syntetisk toppvisning i profilbygger; faktiske filer i eksisterende forhåndsvisning etter bruk av profil. Direkte faktisk forhåndsvisning fra Setup åpen. |
| RAP-108 | Implementert: profilidentitet, revisjon, modulvalg, profil-/logoavtrykk i manifest. |
| RAP-109 | Implementert: portabel depotprofil med begge logoer og varianter, ingen jobbdata. |
| RAP-110 | Implementert: eksplisitt kopiering fra a11-profil uten å slette original. |
| RAP-111 | Implementert: E også valgfritt i DOCX/ODT. Praktisk Word/LibreOffice-akseptanse åpen. |
| RAP-112 | Delvis: samlevurderingsrad skiller kildereferanse/telling; verifiser 19 i kilde mot 20 medlemmer og 35 i annen gruppe. |
| RAP-113 | Delvis: trinn 7 blå i faglig gjennomgang; samlet vindus-/navigasjonsharmonisering åpen. |
| RAP-114 | Åpen: full layout- og metadataakseptanse av alle formater, grafisk profil, paginering. |
| RAP-115 | Åpen: felles ressursregister, system-ID/alias/leverandør og autoritative standardtekster. |
| RAP-116 | Åpen: rapporthistorikk, periodeavstemming/tidslinje og aktive arkivdeler. |
| RAP-117 | Åpen: individuell KS/depot-komposisjon i en samlet intern pakke; a12 bruker intern variant for begge. |
| RAP-118 | Syntetiske regresjonstester; Windows native, praktisk rapportakseptanse og full test.bat gjenstår. |

RAP-71/72, 89/90, 96–99 er videreført gjennom eksisterende
depotprofilregister; RAP-91–94 er delvis levert (vedlegg E i redigerbare
formater). Eldre åpne krav er ikke lukket automatisk.

## v0.3.2-a11 – rapportprofiler og oppfølging av praktisk a10

| ID | Status og krav |
| --- | --- |
| RAP-67/68 | Lokal systemprofil: sletting og import/eksport implementert i a11; eksisterende delsøk og valgliste gjenbrukt. Eldre hash-only profiler kan velges med eksakt ID. |
| RAP-69/70 | Åpen: felles ressursregister (system-ID, navn, leverandør, alias, standardtekster og merknader), ikke dupliser dagens lagring. |
| RAP-71/72 | Implementert: egen rapportprofil inkluderer depotnavn/logo, typet portabel JSON for rapport og system. Felles depotprofil på tvers av appen og samlet ressursbasepakke gjenstår. |
| RAP-73 | Eldre systemprofiler leses som før; migrering til fremtidig samlet ressursregister åpen. |
| RAP-74–77 | Åpen rapporthistorikk og eksplisitt skille tidligere eksport/nytt utkast; overordnet målmappe kan nå åpnes før generering (75). |
| RAP-78 | Direkte generering og eksport med eksplisitt bekreftelse implementert; native test åpen. |
| RAP-79–83 | a10 leverte A12/A13-projeksjon, G-referanser, separate måleenheter og gruppedetalj; faktisk paneltest åpen, videre forenkling av samordning åpen. |
| RAP-84–88 | Åpen: periodetidslinje, periodeavstemming og aktive arkivdeler, avstemning inventar/dokumentreferanser/PUID og grafisk formatprofil. |
| RAP-89/90 | Rapportheader, hoved-/detaljmoduler og formater lagres separat i gjenbrukbar profil; eksisterende modulkatalog og motor beholdt. Videre oppdeling av byggeklosser åpen. |
| RAP-91–94 | Åpen: harmonisert førsteside/tabellflyt, dokumentintern G-navigasjon, valgfritt E i DOCX/ODT, metadata-/kladdesjekk. |
| RAP-95 | Regresjonstester utvidet for profilvalg og mottakere; full Windows test.bat og praktisk akseptanse åpen. |
| RAP-96 | Implementert: uforanderlige standardprofiler Kort/Middels/Full, velg og tilpass fritt uten lagring. |
| RAP-97 | Implementert: lagre egne avledede profiler, sett eksplisitt standard per rapporttype, bekreft overskriving/sletting. |
| RAP-98 | Implementert: portabel logo i JSON, normalisert PNG; ikke avhengig av kildefilens sti. |
| RAP-99 | Typet versjonert profilkonvolutt gjenbrukbar for flere appoppsett. Kun rapport/system aktivert; kartlegg øvrige eksisterende profiler før utvidelse. |

Reell medium a10 depot: 98/55/43 kildeposter, to samlevurderinger,
42 restpunkter og én informasjon; alle manifestposter/HTML-lenker
samsvarer. Ingen ny vurdering eller kontroll av originalt uttrekk.

## v0.3.2-a10 – RAP-60–66

| ID | Inkrement / akseptanse |
| --- | --- |
| RAP-60 | Merknader/depot: separat antall tekniske kildeposter, direkte vurderte, rapportvalg, åpne restpunkter og eksplisitt informasjon; ikke forveksle separat A32-merknad med A13-vurdering. |
| RAP-61 | Gjeldende samlevurderinger per entydig omfang, G-referanse, test-ID, status, kildefordeling; dobbeltklikk gir begrunnelse, registrering og maksimalt 100 medlemmer med rute til eksisterende faglig arbeidsflate. |
| RAP-62 | Gjenbruk unik verifisert lagret A12-indeks for jobb, depot-SHA og profil; les A13-hendelser, verifiser revisjon igjen, intet automatisk indeksbygg eller teknisk kontroll. Ukjent ved fravær/tvetydighet. |
| RAP-63 | Depotvurdering per eksakt omfang synlig separat; ingen automatisk arving til arkivdel. |
| RAP-64 | KS/depot: kort format-/datalenkeområde, konklusjon før kapittelliste; behold alle ankere og native dokument-TOC. |
| RAP-65 | Flytt dokumentenes ledsagerfilreferanser til rapportidentiteten før TOC; unngå isolert side foran vedlegg. Synlig manglende navn/leverandør uten gjetning. |
| RAP-66 | Norske eksplisitte dialogvalg, Avbryt som sikker standard. Behold mottakersperrer, modulvalg, logo, frosset pakke og alle råposter. |

Implementert i felles kodebane. Faktisk a9 medium depot verifisert med
manifest, lesbare dokumenter og komplette registre; praktisk a10-akseptanse
på Windows (inkludert native testport og begge mottakere) åpen.

## v0.3.2-a9 – RAP-48–59

a8 medium depot: 12 filer, 11 manifestposter og 145 HTML-lenker avstemt.
98 kildeposter, 55 vurdert, 43 uten direkte vurdering; 42 krever vurdering,
1 informasjon. Fem eksakte samordningspopulasjoner, ikke fem nye vedtak.
Ingen endring i kilde- eller fagregister. Kode og syntetiske tester i a9;
native Windows, rapportformatvisning og ny faktiske pakker er restakseptanse.

| ID | Inkrement / akseptanse |
| --- | --- |
| RAP-48 | Vertikal, justerbar splitter med vannrett håndtak; parametere vises først, lokal andel huskes, skjules ved generert forhåndsvisning. |
| RAP-49 | Restpunkter skiller uvurderte poster som krever vurdering fra eksplisitt informasjon; totalen beholdes. |
| RAP-50 | Vis alle fem eksakte samordningspopulasjoner i faktisk a8-grunnlag, rådgivende. Ikke automatisk videreføring. |
| RAP-51 | Arkivdelvolum med totalsum, hovedtall og samsvar eller ukjent for fire målinger. |
| RAP-52 | Delvis registreringsårsserie merkes med antall dokumenterte arkivdeler; ingen fabrikkert samlet serie. |
| RAP-53 | Nummererte H2/H3-overskrifter og hierarkisk HTML-innhold; trykkformat har egen TOC. |
| RAP-54 | Lego: separate detaljmoduler for system/historikk, inventar, årsvolum, periode og format. Obligatoriske registre består. |
| RAP-55 | Hovedrapportens samlemerknad én gang; B/C viser henvisning til den, de komplette registrene består. |
| RAP-56 | G-referanse fra restpunkt/samsvar og vedlegg til hovedrapportens stabile anker. |
| RAP-57 | Norsk lesestatus i visningen, original kode uendret i råregister. |
| RAP-58 | Retest lokal logo, profil, PDF med/uten E, DOCX, ODT og alle mottakervalg. Native visning må bekreftes. |
| RAP-59 | Syntetiske regresjoner begge rapporttyper, detaljmoduler, uendrede råfiler, ankere, eksakt samsvar. Full Windows-test åpen. |

Native 15: oppdater testdobler for viewer, dokumentcheckpoint, indeks,
validering, kombinert konklusjon og guidet gjennomgang; aktualiser
kolonneskjema, tallrepresentasjon og geometri; lukk SQLite eksplisitt,
gi Qt testtråder arbeidsmulighet, bevar full traceback. Rett initial
tabelltilpasning. De 15 må kjøres på klient med vanlig Python/PySide6.
Ingen endret godkjenningsregel; ingen test er markert som forventet feil.

- a8: Valgfri redigerbar LibreOffice Writer-rapport (.odt) for KS/depot/intern pakke, identiske moduler og frosset filmanifest. Krever lokal LibreOffice Writer; ingen ny Python-avhengighet.

## v0.3.2-a8 – RAP-28–47

Praktisk a7 depot/Middels: 14 filer, 13/13 manifestførte filer, 108/108
HTML-lenker, 98 tekniske kildeposter, 55 vurdert i to puljer, 43 uvurdert.
32 PDF-sider og 17 Word-sider (LibreOffice), 6/6 diagramdataserier.
Ingen ny kontroll eller endring av status. Følgende a8-arbeid er
implementert; native Windows/Word og faktisk flere mottakerpakker gjenstår.

| ID | Leveranse / restakseptanse |
| --- | --- |
| RAP-28 | Søk på del-ID, systemnavn og leverandør; treffliste og eksplisitt Hent, alle profilfelt. |
| RAP-29 | Lokal profilindeks for nye/kompletterte profiler; eldre hash-nøkkel må hentes eksakt én gang, fyll manglende felt og Husk. Lokal historikk ikke lagret. |
| RAP-30 | Sammenhold samme kontrolltema, verdi, fil, eksakte XML-linjer og antall på frosset mottakerregister; kun rådgivende og avgrenset. |
| RAP-31 | Gjenbruk eksisterende verifiserte samlevurderingseditor, tydelig hint når kun Arkade-posten gjenstår; fornyet bekreftelse og kilde-/revisjonssjekk, ingen automatisk arv. |
| RAP-32 | Restpunkttabell per kilde/kontroll med lenke til første uvurderte post og separate telleenheter. |
| RAP-33 | Merket faglig konklusjon eller formell beslutning, begrunnelse og vilkår; uendret status/konfliktvarsel. |
| RAP-34 | KS-innstilling i KS; i depot kun når faktisk innstilling/tekst er registrert, uten å utgi den for depotvedtak. |
| RAP-35 | Samlet volum per arkivdel i hovedrapport, periode/arkivdelstatus separat; ukjent er ikke null. |
| RAP-36 | Identitet og UTKAST i A–D, fagregister og paginerte registre. |
| RAP-37 | H2/H3-navigasjon, formatlenker og felles G-referanse i HTML/PDF. |
| RAP-38 | PDF: kompaktert tabellflyt, skjul gjentatte registerhenvisninger i C, UTKAST og Side X av Y, lenker fra E til G. |
| RAP-39 | Word: mindre diagramhøyde/avstand, sideskift på overskrift, UTKAST og NUMPAGES; TOC oppdateres i Word/F9. Visuell native akseptanse åpen. |
| RAP-40 | Rullbare/sammenleggbare rapportparametere, større forhåndsvisning etter generering. |
| RAP-41 | Fase/status for generering/eksport, eksakte pulje-/registreringstall og PDF/Word-handlinger i kvittering. Ingen fabrikkert prosent. |
| RAP-42 | Rapporttype separat fra faktisk mottaker og kanonisk arkiveier; advarsel ved depotrapport til annen mottaker. |
| RAP-43 | Entall/flertall i register og statuslinje; enheter og etiketter tydeliggjort. |
| RAP-44 | Regresjon: profil, logo, modulvalg, alle mottakere, manifest, navigasjon, kildeoverlapp og uendret frosset eksport. |
| RAP-45 | Valgfri depotlogo fra lokal PNG/JPEG, metadata renset og bytes frosset i HTML/PDF/DOCX/ODT. Ikke automatisk innhenting av logo. |
| RAP-46 | Lego: felles modulkontrakt og eksplisitte rapportdeler i eksisterende rapportprosess; fullstendig register obligatorisk. Se REPORT-OUTPUT. |

| RAP-47 | Redigerbar ODT via lokal LibreOffice Writer, avgrenset mottaker, logo, moduler og manifest; rett relative lenker etter konvertering. |

RAP-13/15 fra a7 må fortsatt verifiseres på faktisk intern pakke.
Kildeoverlapp er ikke dokumentasjon på objektidentitet, ny normativ regel
eller automatisk vurdering. Ingen private workshopdata i tester eller repo.

## v0.3.2-a7 – RAP-13–27

a6 praktisk eksport: alle tre pakker lest, 56/56 hovedmanifestfiler og
394/394 HTML-lenker avstemt, fire PDF-er og fire DOCX-er. Interne
delingsoversikter hadde eldre hash for hovedrapporten og manglet A–D,
PDF og Word. Ingen endring av lagret evidens eller faglig status.
Følgende er implementert på rapportnivå; native akseptanse er åpen.

| ID | Leveranse og restakseptanse |
|---|---|
| RAP-13 | Endelige delingsoversikter beregnes etter siste format; semantisk validering mot faktisk mottakerinventar. |
| RAP-14 | Eksakt filallowlist for separate og interne pakker, syntetisk privatmarkør i alle formater; ikke anonymisering. Praktisk varierte valg gjenstår. |
| RAP-15 | Intern index med rapportidentitet, status, tellinger og lenker til alle rapportformater og registre. |
| RAP-16 | Kort/middels/full: full legger til eksakt rapport-/katalogbinding; ingen utvidet mottakerrettighet. |
| RAP-17 | Stående hoveddel, liggende A–E, brede hovedtabeller delt med identifiserende kolonne, rapport-ID, sideflyt og native PDF-TOC. |
| RAP-18 | Word med stående hoveddel og liggende vedlegg, sideskift, headerflyt og redigerbare diagrammer; sidetall i TOC krever native Word/F9, ikke antatte pagineringstall. |
| RAP-19 | System-ID/profil, navn, leverandør og generell beskrivelse; separat ikke-gjenbrukt lokal historikk. Eksplisitt innlesing av eldre profiltekst. |
| RAP-20 | Samme rådgivende tekstregel i depoteditor under skriving, ved bekreftelse og i rapport; ingen automatisk statusendring. |
| RAP-21 | Profilstatus, gruppe- og observasjonstall i hovedrapporten, full tabell C. Uverifisert = ikke dokumentert. |
| RAP-22 | Antall samlevurderinger, valgte kildeposter i puljer, uttrekksvurdering og øvrige valgte registreringer; ikke objektantall. |
| RAP-23 | Dokumentobjekter, beskrivelser, fysisk A210-inventar og PRONOM-observasjoner med kilde/omfang. |
| RAP-24 | HTML innholdslenker, tydelig vedleggsnavigasjon, rapport-ID øverst i vedlegg og PDF/Word-lenker når tilgjengelige. |
| RAP-25 | Eksportbekreftelse med mottaker, antall og mål; åpne hovedrapport/mappe fra kvittering, PDF/Word direkte. |
| RAP-26 | Faktisk frosset pakkescope og valgt faginnhold i statusfelt; nye valg krever ny forhåndsvisning. |
| RAP-27 | Regresjonsmatrise KS/depot/intern og HTML/PDF/Word/E, semantisk manipulert guide, mottakermarkører og formatlenker. Full Windows-test og native visning gjenstår. |

RAP-01–12 og tidligere QA/EW-krav består. Ingen ny Noark-kontroll.

## v0.3.2-a6 – RAP-01–12

| ID | Leveranse / restakseptanse |
| --- | --- |
| RAP-01 | Felles faglig rapportstruktur, rapportidentitet og hovedvurdering før teknisk detalj. |
| RAP-02 | PDF TOC foran faginnhold, bokmerker, vektede tabeller, overskriftsflyt. |
| RAP-03 | E med alle kildeposter og G-referanse til fellesmerknad; råregistre uendret. |
| RAP-04 | Alle PUID-grupper fra valgt verifisert PRONOM-profil, navn/versjon, antall, profilstatus. |
| RAP-05 | Fysiske filer kun fra eksakt verifisert A210-inventar, separat fra dokumentobjekter og observasjoner. |
| RAP-06 | Jobbnavn, Arkade-periode, deklarert periode, observerte år og separat faglig vurdering. |
| RAP-07 | Én tydelig HTML-vedleggsnavigasjon, ny fane. |
| RAP-08 | PDF-årsdiagram med tegnforklaring. |
| RAP-09 | Word: vektede tabeller, radsplitting kontrollert, redigerbare diagrammer med innebygde data; TOC-felt. |
| RAP-10 | Systembeskrivelse hentes og huskes eksplisitt etter lokal systemprofil, ikke i Work. |
| RAP-11 | Rapport-ID, DWM-versjon, rapportrevisjon, tidspunkt og manifest. |
| RAP-12 | Syntetiske regresjoner begge mottakere. Åpen: faktisk Windows-akseptanse, Word-oppdatering, PDF/HTML, test.bat og releaseport. |

Ingen endret kontrollmotor, godkjenning eller arkivdata. Ingen ny pakkeavhengighet.
Faglig motstrid skal avklares av bruker; ikke automatisk reklassifisering.
Historisk eller manglende statistikk og omfang skal ikke tolkes som null.

## v0.3.2-a5 – rapportakseptanse

| Prioritet | Oppgave | Status |
| --- | --- | --- |
| P0 | Hovedvurdering først i begge rapporter, avsender, mottaker, systembeskrivelse, advarsel ved mulig motstrid | Implementert; syntetisk regresjon |
| P0 | Avgrenset kobling på dokumentert status, antall og fil/linjer; gjenbruk av tidligere ensartet vurdering etter bekreftelse | Implementert; tidligere historikk og separate kildeposter beholdes |
| P0 | INFO/NOTE og øvrige kildestatuskoder; vis kildetall og DWM-forekomster separat | Implementert |
| P1 | A–D fra samme verifiserte modell i KS/depot, årsvolum, perioder, arkivdeler og missing som ukjent | Implementert; fysisk filantall bare der lagret |
| P1 | PDF bokmerker/TOC, valgfritt komplett kildepostvedlegg E, Word TOC/sidetall og metadata | Implementert; native visuell akseptanse gjenstår |
| P0 | Test på faktisk Work: to opprinnelige puljer, gjenstående Arkade, riktig mottakervalg, frosset eksport og full test.bat | Åpen Windows-akseptanse |

Ikke ny kontroll, ikke nytt vedtak; samme A13-ledger/A32-katalog/A23-frysing.
Rapportsystembeskrivelse er tekst for utkastet, ikke ny kanonisk metadata.
Vedlegg C viser inntil 100 individuelle valgte funnvurderinger med totaltall.
PDF-vedlegg E skriver alle kildeposter i kompakt form; full XPath, objekt-ID
og proveniens beholdes i maskinlesbare følgefiler. Eksport er ikke anonymisering.

## v0.3.2-a4 – tilbakemeldinger 21.12.2026

| Prioritet | Oppgave | Status |
| --- | --- | --- |
| P0 | Samordne DWM/Arkade også innen verifisert arkivdel; samme gruppemerknad og historikk | Implementert, regresjonstest |
| P0 | Gjenstående Arkade-kildepost kan kvitteres med bekreftet gjenbruk av tidligere merknad, uten å endre tidligere funn | Implementert |
| P0 | Hovedvurdering av uttrekk tydelig først; samlet oversikt over avviksmerknader og depotbeslutninger, separat mottakervalg | Implementert |
| P0 | Rapportpakke med eksakt frosset forhåndsvisning, lesbar i mørkt tema, synlig fremdrift og ferdigmelding | Implementert; native test åpen |
| P1 | Filter Alle / kommenterte / ikke ferdig; direkte fellesmerknad; strukturrekkefølge 1–9 | Implementert |
| P1 | Vertikal splitter, dialog foran eier, lesebasert arkivdeloppslag i beslutningseditor | Implementert; native test åpen |
| P1 | HTML-vedlegg A–D øverst i ny fane; valgfrie samlede PDF og Word | Implementert; avhengigheter og native eksport må retestes |
| P1 | Rapportens arkivdel-, avviks- og periodevedlegg med etterprøvbare data | Implementert, videre lesbarhet testes |
| P0 | Full Windows test.bat; praktisk A–D, 19+1 og 35+1, faktisk rapport for begge mottakere | Åpen akseptanse |

Rå kildeposter beholdes. Antall objekter og kildeposter må ikke blandes; ingen
automatisk objektidentitet eller godkjenning. Eksisterende KS-mottakervalg beholdes.
Separate lesetilgang i editor, ikke generell opplåsing av skrivearbeidsflater.
Versjon a3 er committet/pushet ifølge bruker. Ingen ny kontrollmotor.

## v0.3.2 – workshopoppfølging (21.12.2026)

a1-r04 fungerer ifølge bruker; a1 pushet (dd115fdc9a).
**a2 + a3 implementert i samlet a3-delta:** MP-10/11, QA-08/09:
direkte «Vurdert – ingen merknad» for nivå og egnede beskrivende
målerader. Brukeren velger hvert mål eksplisitt, batch bare uvurderte,
atomisk eksisterende strukturregister. Ingen KS-status, arv eller
depotvedtak. QA-05/MP-06: deklarerte datoer, opprettet/avsluttet,
arkivdelstatus, observerte år og eksakt periodevurdering i trinn 5–7
og rapport. Sperrede eller ikke valgte perioderegistreringer formidles
ikke som vurderte år i mottakerrapport.
Native Windows-akseptanse og full test.bat åpne; a4 og senere uendret.

P0/r04 før a2: felles vinduspolicy på sentrale faglige editorer
(KS samlet/individuell, struktur, periode, depot, merknad, objekt,
metadata/format og relevante rapportdialoger). Implementert resizable
modal og innholdssplittere; norsk knappetekst. Native Windows-akseptanse
inkludert maksimer/gjenopprett, skjermbytte og husket normal størrelse
gjenstår. Ingen endring i trinn 5–7-navigasjon.

QA-06 / GROUP-01–03: **a1 implementert i delta**, utvidelse av a32s
bekreftede avklaringspuljer, ikke parallell KS. Bruker bekrefter én
status, begrunnelse og to separate rapportvalg for inntil 100
uvurderte direkte arkivdelbundne medlemmer i kilde-/test-/M-ID-/
verdi-/alvorlighetsgruppen. Heluttrekk tillates ved direkte binding
for alle valgte medlemmer, ellers individuell vurdering. Bekreftet
plan binder medlemsnøkler, statusfordeling, omfang og rapport/indeks;
ny preflight under eksisterende A13-lås. Alle fire eksisterende
fagstatuser tilgjengelige; akseptabelt avvik er ikke depotvedtak.
Tidligere vurderte/avklarte medlemmer overskrives ikke; avbrudd
beholder faktisk lagrede, neste pulje krever ny bekreftelse.
Additiv gruppeidentitet per A13-hendelse, ingen ny ledger. HTML
viser felles merknad én gang per gjeldende pulje/mottaker; detaljrader
lenker dit, CSV/JSONL beholder enkeltfunn og gruppe-ID. Ved senere
individuell vurdering oppdateres gjeldende medlemstall, historikk
beholdes. Ingen sammenslåing av DWM-/Arkade-evidens eller normativ endring.

r03/P0 før a2 (erstatter r02s for strenge vilkår): M052/N5.15,
M053/N5.22 og M054/N5.25 samordnes ved eksakt statusverdi og antall
i komplett verifisert KS for heluttrekket. Eldre inline-evidens
inkludert. Verken felles XML-linjer eller direkte arkivdelbinding kreves
for et felles faglig tema i heluttrekket; ingen objektidentitet eller
arkivdelsfordeling utledes. Originale kildeposter og referanser beholdes.
Ulike antall/verdier og flere tvetydige aggregater holdes separat.
Bekreftet handling gjelder eksakt valgt medlemskap og begge kilder.
Vis antall 19 DWM-saksmapper, ikke 20 objekter; Arkade som kilde med
egen status, 20 kildeposter i sporbarhet og rapport. Workshopregresjon
35/19/10/9/5 -> fem temaer; native akseptanse på faktisk Work før a2.

P0/a4: trinn 6 og 7 skal oppleves som én sammenhengende arbeidsløype
i Enkel Modus; harmoniser vindusstørrelse, plassering og neste/tilbake
med verifisert kontekst og beholdt arbeidsposisjon. Ingen endring i r02.

Akseptanse: 20 syntetiske treff med én tidligere individuell
vurdering → 19 samlet; uendret tidligere event, 20 faglig ferdige,
original ERROR uendret, én HTML-merknad og 19 sporbare detaljrader.
Test heluttrekk/arkivdel, uentydig binding, avbrudd, store grupper,
samlet revisjon, mottakervalg, individuell etterfølgende endring.
Native Windows/Qt og virkelig Work, frosset A23-rapport og samlet
faglig linje → depotvedtak gjenstår. Eldre DWM skal ikke skrive samme
Work samtidig. Mer enn 100 krever nye eksplisitte puljer; avklaring
er ikke ferdig vurdering. P0 ved faktisk blokkering i QA-03/04.

Videre plan (åpent): a2 MP-10/11 og QA-08/09 status uten merknad og
eksplisitt nivå-/radvurdering; a3 QA-05/MP-06 skille deklarert
arkivperiode fra avsluttetDato i oversikt og rapport; a4 QA-08/09/10
felles status og rapport fra fire veier; a5 QA-03/04/05/12 retest;
a6 QA-10 avstem Rogaland v2.0s 30 punkter mot A15, behold
Noark-spesifikke avgrensninger og depot/sjekkliste-separasjon; a7
QA-01/02 GUI og QA-07 akseptanse. Tidligere oppgaver beholdes.

## a36 – hovedtall og vurdering i trinn 5

r02: praktisk observerte layout-/statusfeil korrigert: full bredde,
adaptive søyler, status som standard og KS uten tall som tekst.
Ingen endring i evidens eller lagring; native akseptanse åpen.

Implementert: dynamisk søylebredde, forkortelse og rotert etikett,
full hover, per-panel overstyring beholdt. Valgbart merknadspanel
gjenbruker rapportbundet A32/A24, direkte noter og eksisterende
depotbeslutning. Historikk fra samme ledger; A33-øyeblikksbilde
etter eksplisitt trinn 7, aldri ukjent som null. Ingen nye registre,
Source-endring eller automatisk indeksering. Full faglig linje →
depotvurdering → mottakerrapport og native test.bat fortsatt åpen.

## a35 – innhold og layout, trinn 5

### a35-r03

Implementert adaptiv selvstendig diagramflate med tre retninger per
panel (Auto, vertikal, horisontal). Arkivdelstabler summerer nivåer, ikke
unike dokumenter; delgrunnlag markeres, målingsskalaer holdes adskilt.
Eksisterende data, filter, omfang og rapportkjede beholdes. Native
akseptanse og test.bat gjenstår.

### a35-r02

Trinn 5: grafisk fremstilling med separate målingsskalaer og kombinerte
tabeller; globalt/lokalt visningsvalg. 17 referansemetadata i eget
verdilistepanel, 15 med eksisterende A130-fordelingsfelt; M056 og M508
uten kategorifordeling, ingen ny XPath. M506 v5.0-spesifikk, uten fallback
til andre versjoner eller helhet; M500/M502 supplert. Referanseverdier og
historisk semantisk kobling skilt fra normativ vurdering. PUID-stabel bare
ved eksakt antallsavstemt helhetsinventar, første valgte PUID per fil.
Native akseptanse, full test.bat og faglig linje → depot → rapport gjenstår.


Implementert: valgbare fagpaneler med A250-/A130-/Siegfried-grunnlag.
Fagdata leses fra rapportens verifiserte evidens; ikke fra siste tilfeldige
kjøring. Eksakt arkivdel eller ukjent verdi, ingen fallback til helhet.
Siegfried per arkivdel krever eksisterende dokument-/formatvisning.
Kategorioversikter avgrenses til 30 og øvrige kategorier markeres.
Ingen nye kontroller eller endringer i faglige registre. Praktisk test
av respons og omfang med store/flere arkivdeler, samt videre faglig
gjennomgang → depotvurdering → rapport, gjenstår.

## a34 – praktisk oppfølging av a33

r06: Praktisk r05-topplayout bekreftet; arkivdeltabell supplert
med Mapper og Dok.beskr., uten ny analyse. Native akseptanse åpen.

r05: Kompakt fast topp for arbeidsfasene. Behold samme velger/signal,
vis Lagre ved nødvendig lagring; opprinnelig presentasjon gjenopprettes.
Praktisk Windows-akseptanse av r05 gjenstår. r04-layoutene bekreftet av bruker.

r04: Korrigerer observerte r03-layoutavvik: direkte ikonvalg, ulike
paneltopologier og pikselproporsjoner, minimumsbredde og native kolonnefit.
Windows-akseptanse åpen.

r03: Fleksibel plassering, kompakt arbeidsflate, årsstolper horisontalt,
arkivdelsøk og fokus på ett panel. Native akseptanse og tilsvarende
arbeidsflate for øvrige trinn gjenstår.

r02: Observerte layoutavvik etter a34; eksplisitt kolonnefit etter lasting,
brukerdrag som eneste manuell bredde i trinn 5, kompakt felles årsdiagram
og rulling av sentral flate. Native test gjenstår.

Praktisk observert: batchregistrering og 54/54 tekniske deljobber fullført
uten valgfri indeksering. BUG-01: automatisk ressursdialog uansett indeksvalg.
Implementert retting med uendret snapshot-/preflight-kontrakt.
GUI-01–04: bedre førstevisning av kolonner og grafiske kort i trinn 5,
årsdiagram fra lagrede A250-serier (fire uavhengige objektnivåer) og
omfangsstyring. Ukjent er ikke null. Bekreftet A250-status error betyr
kontrollutfall (feil eller avstemmingsavvik), ikke mislykket kjøring.
DIAS-perioden vises med kildemerking, ikke endret eller erstattet.
Gjenstående: praktisk verifisering av målbildet og øvrige faglige ruter,
samt kontroll av faktisk periodemetadata. Se GUI-ToDo.

## QA-12 – Indeksstatus, gjenbruk og Innsyn (2026-12-17, implementert i a33-delta)

Ny funksjonell indeksretting før release, samordnet fra to praktiske
a32-observasjoner. Kodegrunnlag: dev-0.3.1-alpha,
`60303fd4a4fff6ed468b6b6c841b55bfe597a22b`. Implementert på dokumentasjonscommit 200a099. Native akseptanse gjenstår. Tidligere indeksoppgaver og QA-01–11 består.
[Endringsforslag, teknisk grunnlag og testmatrise](DWM-ENDRINGSFORSLAG-INDEKSSTATUS-A270-A280.md).
[Målbilde 24](../design-reference/noark5/prinsippskisser/24-indeksstatus-og-klargjoring-mal.png).

| Del | Prioritet | Akseptansemål |
| --- | --- | --- |
| QA-12.1 | P0 / a33 | Passiv statusdialog: avgrenset historisk status, aldri automatisk SHA-256/XML/dyp SQLite-kontroll/inventar/bygging. Ukjent ved manglende historikk. |
| QA-12.2 | P0 / a33 | Eksakt UID/Work/rapport/revisjon/policy; gjenbruk eksisterende Store og kvitteringer. Autoritativ felles projeksjon i 4/5, Enkel/Avansert og Innsyn. |
| QA-12.3 | P0 / a33 | Full verifisering ved eksplisitt oppdatering og nødvendige kontroller før bruk/start. Preflight bare valgte operasjoner og nødvendige avhengigheter. |
| QA-12.4 | P0 / a33 | Innsyn: ikke dokumentplan/inventar ved rent metadatasøk. Dokumentgrunnlag ved behov, samme integritetskrav. |
| QA-12.5 | P0 / a33 | Avbrudd/lukking, reell fremdrift og separat historikk; siste vellykkede kvittering beholdes. Native Qt og store Work. |
| QA-12.6 | P1 / a33 | Målbilde 24: skille fullføring, verifisering og dekning. Norsk terminologi, to paneler, statusfarger, proporsjonal stolpe og tekniske detaljer. |
| QA-12.7 | P2 / a33 ved trygg gjenbruk | Direkte filtrert dokumentdekning og eksisterende klargjøring for nytt forsøk; ingen automatisk omkjøring eller parallell motor. |

Implementert QA-12.1/3/4: passiv åpning uten fullkontroll,
eksplisitt fullkontroll og behovsstyrt dokumentgrunnlag. QA-12.2
gjenbruker eksisterende lokale Store med eksakt observasjonsbinding;
annen klient uten cache viser historisk kjøremarkør/ukjent, ikke
automatisk gjeninnlesing av Work-kvitteringer. QA-12.6/7: to paneler,
farger, dekning og direkte feilfilter, med eksisterende detaljer og
nytt forsøk. QA-12.5 og visuell praktisk akseptanse står åpne.

Gjennomfør T01–T12 og grafiske akseptansekriterier i endringsforslaget,
instrumenter fravær av tunge kall ved passiv åpning, test faktisk
obligatorisk verifisering, avbrudd og native Windows. Særlig stor
eksisterende indeks, tom/delvis cache, restart/annen klient, eldre
Work og konflikt i binding. P0 før P1/P2; gå videre til QA-07 etter
a33, eventuelle nye inkrementer ved blokkerende funn. Ikke gjør
A270/A280-utførelsen til release- eller depotgodkjenningskrav.

## QA-08–11 – vurderingsintegrasjon og depotrapportering (2026-12-16)

Enkel modus skal støtte veiledet faglig gjennomgang uten omfattende
forkunnskaper. Avansert modus skal gi fri navigasjon og innsyn i
rå evidens etter behov. Begge bruker samme faglige grunnlag.
Behold HTML-rapportens hovedtall, arkivdelstatistikk, årsdiagrammer
og avviksseksjon. Rett inkonsistent status («ikke vurdert» der en
vurdering finnes) og manglende registrerte vurderinger i rapporter.
Grunnårsak må verifiseres per symptom. Stikkprøver og valgfri
Unknown-underinndeling er supplerende, ikke releaseblokkerende.

| ID | Prioritet | Akseptansemål |
| --- | --- | --- |
| QA-08 | P0 / a24 | Samme autoritative vurdering og revisjon vises konsistent i relevante flater, uavhengig av modus. |
| QA-09 | P0 / a25 | Vurderinger, begrunnelser, status, avvik og konklusjon i valgt depotrapport; faglig og teknisk status adskilt. |
| QA-10 | P1 / a28 | Arbeidsvei fra arkiv/arkivdeler og perioder til avvik og samlet beslutning, uten obligatorisk gjennomgang av alle nivåer. |
| QA-11 | P2 / ved naturlig arbeid | Rapportmaler/moduler, stikkprøver, valgfri gruppering av Unknown etter endelse og senere DWM-analysator. |

### QA-08 – lagre, lese og vise

**a24 (implementert, syntetisk verifisert; ikke sluttakseptert):**
Depot- og perioderegister er uavhengig lesbare når KS/A33 er
utilgjengelig. Delstatus viser ukjente aggregater og sperrer komplett
rapporteksport. Avansert og A32 bruker felles periodebinding; faktisk
Work benyttes, unik eldre nested plassering beholdes, konflikt sperres.
Trinn 5 leser kun vurderinger ved retur, trinn 6 oppfrisker eksisterende
A33 og faglige kilder etter lagring/spesialist, trinn 7/Analyse leser
aktuell projeksjon. Ingen nye registre eller normativ kontroll.
Fortsatt åpent: praktisk rundtur for KS, struktur/målerad/objekt,
gruppe-/samlemerknader, PUID, kontekst og sjekkliste; rapportintegrasjon
i QA-09, KS/A29-grunnlag i QA-03/04. Ikke erklær QA-08 lukket.

- Inventer eksisterende writer/reader pr. familie: samlet uttrekk og
  arkivdel, perioder, direkte KS-funn, gruppe-/samlemerknader,
  struktur/nivå/målerad/objekt, PUID/format, kontekst og sjekklistesvar.
  Gjenbruk Work-registre, A33 statusprojeksjon og eksisterende editorer.
  Ikke opprett enda en vurderingsdatabase eller en felles boolsk status.
- Test samme jobb-UID, rapport/SHA, arkivdel-systemID, funn-/mål-ID og
  revisjon: registrer begrunnelse i Avansert; vis i relevant Enkel-flate
  og trinn 7; rediger fra Enkel; se i Avansert, Analyse og spesialist
  etter retur/oppfriskning; lukk og åpne på nytt. Gjenta for hver familie
  hvor det finnes editor. Vurdering på ett omfang arves ikke automatisk.
- Merk ikke vurdert, vurdert, avklaring, ikke relevant, ikke dokumentert,
  uverifiserbar/utdatert og faktisk teknisk feil korrekt. Skill merknad,
  eksplisitt faglig status og formell beslutning. Bevar identitet,
  bruker/tid/historikk, original evidens, kildebindingsvern og gammel Work.
- Ingen omkjøring eller skjult gjenoppbygging ved lesing; ingen feil
  status ved mislykket innlasting. Store funnsett og manglende A29
  må ikke føre til at andre verifiserte vurderinger forsvinner.
  Hvis QA-03/04 sperrer relevant grunnlag, avklar/lever disse først.

### QA-09 – rapport og beslutning

**a25 (implementert i delta, syntetisk kontroll):** A32 foreslår
verifiserte valgbare fagposter til depot (ikke KS), viser valget inline
med fullstendige paginerte registre, eksakt arkiv/arkivdelstatistikk,
status, år/perioder og egne depotvedlegg A–D i A23s frosne pakke.
Sjekklistesvar uten mottaker er med i intern status, ikke rapporttekst;
ingen godkjenningsprosent. A13s direkte KS-valg beholdes.
Eldre assessed HTML har separate tekniske og faglige statuser; eldre
jobblisterapport A–D er fortsatt en teknisk/periodisk oversikt, ikke
en mottakeravgrenset beslutningsrapport. Full praktisk akseptanse og
eventuelle dekningshull i QA-03/04 er åpne.


- Kartlegg alle aktive rapportinnganger, spesielt eldre
  `depot_validation_report.assessed.html`, hovedrapport med vedlegg A–D
  og A32/A23 frosset rapport. Eldre HTML-badge beregnes fra teknisk
  status/avvik selv med registrert accepted; materialisering fletter
  samlet beslutning, ikke alle fagregistre. Demonstrer med syntetisk
  fixture før endring. A32 har eksisterende fagkatalog og mottakervalg.
- Ett verifisert, revisjonsbundet rapportgrunnlag; gjenbruk eksisterende
  presentasjon med arkiv/arkivdel/nøkkeltall og stolper. Vis gjeldende
  uttrekks-/arkivdelvurdering, periode (deklarert/observert/vurdert),
  avvik med kommentarer og direktestatus, PUID/Unknown, struktur og
  øvrige relevante faglige registreringer samt samlet konklusjon,
  restavvik og evidens. Vis registrerte sjekklistesvar etter mottakervalg
  og ufullstendighet uten å påstå fullført sjekkliste.
- Standard intern depotmal inkluderer relevante aktuelle faglige
  vurderinger; tydelig oversikt over ekskluderte/sperrede forhold,
  begrunnelse og rapportmottaker. Arkivskaper-rapport er separat; ingen
  automatisk deling av internmerknader eller rådata.
- Forhåndsvis og eksporter samme verifiserte revisjon/bytes/manifest.
  Kontrollert beslutning med bruker, begrunnelse, omfang, tid og
  ev. myndighet, journalreferanse og vilkår etter eksisterende kontrakt.
  Tidligere frosne rapporter beholdes; ved ny vurdering vis utdatert,
  generer ny rapport eksplisitt. Ingen automatisk vedtaksregistrering.
- Praktisk akseptansetest: uttrekk med tidligere lagrede og nye vurderinger,
  vis dem i app, lagre og gjenåpne; inspiser faktisk HTML, vedlegg og
  rapportpakke linje for linje mot kildeposter og utvalg. Ingen godkjenning
  hvis vesentlig nødvendig grunnlag mangler, men ikke krev 100 %
  generell sjekkliste. DWM endrer ikke originaler, produserer ikke
  automatisk AIP ved godkjenning.

### QA-10 – arbeidsveier og sjekkliste

**a28 (implementert i delta; native sluttakseptanse gjenstår):**
Trinn 5 viser omfang eksplisitt og viderefører valgt arkivdel til
avvik, periode og PUID. Avviksveien i trinn 6 har rapportbundne
hovedtall, arkivdeloversikt, årsgrafer og periodevurdering uten
obligatorisk gjennomgang av nivåene. Dokumentreferanser og PUID
åpnes i eksisterende spesialister; direkte inngang til låst omfang
uten sikker arkivdel bruker eksisterende KS-indeks. Trinn 6 og 7
åpner samme sjekkliste/METS med entydig jobb/rapport/omfang.
Rapportforutsetningene og mottakervalg er uendret. QA-01 neste.
Praktisk akseptanse: veksle mellom begge arbeidsveier, lagre
vurderinger, sjekk returkontekst og eksporter fra samme Work.


- Behold strukturvei 0–9, Neste/Forrige/Fortsett, Analyse og ekspertens
  direkte innsyn i JSON/HTML/XML, kontroller, logger og Work. Begge
  moduser og begge arbeidsveier skal dele vurderinger og kontekst.
- Avviksorientert: arkivoversikt → arkivdeler, nøkkeltall og årsprofiler
  → vurder aktuelle avvik per del og heluttrekk, også uten sikker
  arkivdel → dokumenter/PUID/Unknown ved behov → restpunkter/konklusjon
  → rapport. Hopp ikke over nødvendige faglige kontroller. Direkte
  detalj/retur til samme gruppe og omfang; ingen tredje wizard.
- Generell sjekkliste er tverrgående for hele depotprosessen,
  Noark 5-spesifikk validering er selvstendig supplement. Bruk
  eksisterende 49 kontrollpunkter/8 tekstfelt, METS og vurderingshistorikk
  der relevant. Koble evidens, ikke auto-besvar eller krev dobbelt
  registrering. Fullført generell sjekkliste er ikke et absolutt krav
  for depotbeslutning eller v0.3.1; vurder faktisk nødvendig
  beslutningsgrunnlag særskilt.

### QA-11 – supplerende og langsiktig

- LEGO-rapportmoduler (fast depotmal først): innlevering/METS, arkiv,
  arkivdeler, perioder/diagram, kontroller, avvik/merknader, PUID,
  sjekkliste, faglige vurderinger, restpunkter, beslutning og evidens.
  Gjenbruk samme kildekatalog, mottakervalg og rapportprosess; senere
  profiler for valg, rekkefølge, sammendrag/vedlegg og presentasjon.
  Ikke skjul relevant beslutningsgrunnlag, ukjent eller restavvik.
- Stikkprøve: kopier inntil N (f.eks. 5) per valgt PUID/formatgruppe,
  Unknown separat, valgfritt utvalg, dokumenter eksakt utvalgsmetode,
  medlemskap, faktisk antall og kopiresultat; ikke automatisk godkjenn
  øvrige filer. Valgfri Unknown-kopistruktur per normalisert og sikker
  filendelse, inkludert uten endelse; ingen identifikasjon basert
  på endelse alene og ingen endring i Source.
- Senere DWM Unknown-analyse: innholdsbaserte, versjonerte regler,
  f.eks. HTML med tekstlinjer før markør. Dokumenter treff, kilde,
  regel, kandidat og sikkerhet, faglig bekreftelse før klassifisering.
  Behold rå Siegfried/PUID separat. Bruk eksisterende lokal `tmp/nnn`
  (ikke innfør `temp/`) og felles `fil/nnn` godkjent i DAKM-master.
  Ingen normative/endringsregler i dette planinkrementet.

## QA-01–07 – praktisk oppfølging etter a22/a23 (2026-12-16)

Grunnlag: praktiske GUI-observasjoner på a22/a23 og krav til
A29/KS-referanseavstemming. Kode verifisert mot
dev-0.3.1-alpha, commit c4919ef8eb084d3f925ef41c10e7faddd619617a
(v0.3.1-a23). Faktisk klient-Work ikke verifisert. Ikke legg inn
skjermbilder, casestier eller arkivverdier i repo. Ingen normative
kontrollendringer. [Roadmap](../TODO-ROADMAP.md) styrer rekkefølgen.
MP-01–13 og tidligere FR/EW-krav gjelder fortsatt.

| ID | Prioritet / inkrement | Omfang og status |
| --- | --- | --- |
| QA-01 | Høy / a29 | Vinduspolicy trinn 1–7, Qt-geometri og justerbare kolonner; delvis eksisterende a23-layout. |
| QA-02 | Middels / a30 | Implementert: fast tegnforklaring/Y-akse, bare år/søyler ruller; native og praktisk akseptanse gjenstår. |
| QA-03 | Kritisk / a26 | Implementert for depotbundet Arkade-import: komplett A8/A12; syntetisk testet, praktisk native akseptanse gjenstår. |
| QA-04 | Høy / a27 | Implementert i delta: felles lesing, direkte nivå 0/8/9, separat kontrollgrunnlag og kategorifilter; syntetisk testet. Praktisk akseptanse, historiske kjøringskvitteringer og større Work gjenstår. |
| QA-05 | Høy / a31 | Implementert: separate kildeutfall I01/C16/H01–07/I02 og N5.59/60, eksakte lagrede datoer i matrisen. Praktisk diagnostikk på reelle Work og native akseptanse gjenstår. |
| QA-06 | Middels / a32 | Implementert innen eksisterende kontrakt: bekreftet avklaringspulje, A13-hendelser, ingen masseaksept. Native akseptanse og eieravgrensning for eventuell ny beslutningskontrakt gjenstår. |
| QA-07 | Releaseport / etter a33 (a34+ ved behov) | Native Windows, representative store Work, full test.bat og ende-til-ende; funksjonell QA-12 først. |

### Akseptansekriterier

**QA-01, a29 (implementert, ikke sluttakseptert):** gjenbruk
av geometrimodell og tabelltilpasning med normal eierforankret
åpning i trinn 5–7, skjermavgrenset størrelse, retur til foregående
hovedgeometri, splitter/sortering/kolonnebredder og signerte
koordinater i Qt-diagnostikk. Native Windows og praktisk kontroll
av alle innganger/monitorbytte er fortsatt påkrevd. QA-02 neste.

**QA-02, a30 (implementert, ikke sluttakseptert):** felles
YearBarChart med viewportfast tegnforklaring/Y-akse og separat
rulleoffset for årsplot. Serieidentitet, kildeverktøytips,
tabeller og lagrede verdier beholdes; automatisk linjebryting
av eksisterende kontroller og forklaring. Native Qt/Windows
og reell skjerm-/temakontroll gjenstår. QA-05 neste.

**QA-01/02:** se [GUI-ToDo](GUI-TODO.md). Vindu, tabeller og diagram
må fungere på laptop, ekstern ultrabred skjerm og blandet DPI.
Behold brukerstyrt maksimering og returposisjon.

**QA-03 – komplett KS (KS-01–03, GUI-02):**

**a26 implementert, ikke sluttakseptert:** A220 er ikke et komplett
funnregister ved avgrensede resultater; reell import koblet til
depotrapporten brukes som kilde for A8/A12 med verifisert original
og normalisert SHA. Gjenbruker A260s strømparser. Første eksakte
funnnøkkel og gammel vurderingshistorikk beholdes; identiske ekstra
Arkade-forekomster får unik kilde-/posisjonsbundet nøkkel. Nye
Arkade-vurderinger inkluderer kilde-SHA. Eldre vurderingshendelser
med bare depot-SHA og funnnøkkel beholdes uendret; ikke omskriv historikk.
Sperr ufullstendig forhåndsvisning uten koblet import. Gamle komplette
kanoniske projeksjoner uten slik import har fortsatt avgrenset
kompatibilitetsvei (ikke en stor-funn-bane). Ingen ny kontroll eller
automatisk godkjenning. Native test av første innlasting, avbrudd,
navigasjon og store reelle Work i begge modi gjenstår.


- Kanonisk Work med 299, 300, 301 og minst 10 000 syntetiske
  Arkade-feil-/advarselsforekomster skal kunne åpnes i eksisterende KS,
  filtreres på kilde/test/omfang, grupperes og pagineres med verifisert
  total, uten tap eller dobbelttelling.
- Test uendret versus endret/importert på nytt evidens, avbrudd,
  avvist SHA, manglende import og eksisterende vurderinger.
  Gjenoppbygging må ikke miste vurderinger av samme funnnøkkel eller
  feilaktig arve vurdering ved revidert kilde.
- Behold sperrer for manglende/usikkert grunnlag og A32/A33/rapport.
  Ingen oppjustering av MAX_ISSUES alene, uavgrenset minnelasting
  eller forkortet liste presentert som komplett.
- Uavhengig lesing av verifiserte A29- og kontrollgrunnlag ved KS-feil;
  presis feil og brukbar inngang.

**QA-04 – A29 (A29-01–05, GUI-01–04):**

a27 gjenbruker A265/A29/A46 og eksisterende referansedialog. Work-lesing
verifiserer register, valgt A210, rå/inventar-SHA, XML- og rapportbinding,
registerets tellinger og modell; manglende KS blokkerer ikke målerader.
Nye A29-manifester inneholder A210-SHA. Eksisterende kompatible
manifester aksepteres på eksakt kildereferanse. Syntetisk 10 000-test
bygger register, frakobler Source og projiserer like totaler med 10 000
absolutte referanser. Ikke full sluttakseptanse: native Windows,
reelt eldre/stort Work, PUID og registrert historisk kvitteringsavstemming
må verifiseres; ingen ny normativ kontroll eller ny vurderingsmodell.


- Relevant ny komplett godkjent plan inkluderer eksisterende A265.
  Ferdig A265 skal gi eksakt verifisert A29 direkte i nivå 0/8/9.
  Kartlegg profil, plan, kvittering og A210/A250/A260-revisjoner.
- Syntetisk N=10 000 dokumentbeskrivelser, objekter og filer med én
  absolutt referanse per objekt skal vise N absolute-observasjoner
  i verifisert heluttrekk selv ved like totaler. Kontroller separat
  verifisert null, tomme/ugyldige referanser og manglende inventarmatch.
- Avvis feil A210/run/rapport/XML-/indeksrevisjon, råhash eller omfang
  med konkret årsak. Eldre kompatibelt Work åpnes uten skjult bygging,
  kan klargjøres selektivt etter bekreftelse. Source, historisk plan
  og opprinnelige kontrollresultater forblir uendret.
- Skill ikke planlagt, sperret, avbrutt, feilet, manglende evidens,
  gammel registermodell og uverifiserbar indeks. Ikke publiser
  ufullstendig indeks som klar. Kontroller gjenåpning og frakoblet
  Source ved fullt verifiserbar Work-lesing.
- Nivå 0/8/9: A29, fysisk inventar og Arkade N5.32/33 (og relevante
  N5.28/30/34) separat. Snarvei til eksisterende dokumentreferanser,
  forhåndsfilter der mulig, lokal inspeksjon av referanseverdi,
  objekt-ID og XML-linje. Riktig scope, ingen antatt én-til-én-kobling
  eller automatiske KS-funn. Andel bare ved samme verifiserte enhet/scope.
- Responsiv GUI, synlige faser, avbrudd/lukking, mål faktisk tid/
  ressursbruk, PUID MIN/MAX, enkeltfil, klassifisering og supplert
  oversikt. Ingen ny test ved ren lesing.

**QA-05 – journal (JOUR-01–03):**

- I01/I02, H01–H07 og N5.59/N5.60 vises med kilde. Sammenhold
  arkivstruktur, løpende og offentlig journal med separate antall,
  datoavgrensning og lesestatus; DIAS/arkivuttrekk-perioder og
  observerte datofelt holdes adskilt.
- Test lik/ulik årsfordeling, ulike eksakte datoer der de faktisk
  finnes, manglende/uleselig/ugyldig XML, tom gyldig journal og
  ikke kjørt. Manglende kilde er ikke null eller samsvar.
  Heluttrekkstall skal ikke konstrueres som arkivdeltall.
- Behold Arkades periodeskille-semantikk og rapporterte meldinger,
  ikke anta normativ ekvivalens. Faktisk lesefeil undersøkes i
  lokale logger/evidens uten kildeendring.

**a31 implementert, ikke sluttakseptert:** Eksakt A46-bundet masterstatus
og SHA; A210-verifisert Arkade-import med maks. 25 meldinger per test,
prioritert feil/advarsel. Like/ulike årsserier og antall vises
beskrivende; I02s lagrede krysskontroll gjengis. C01, C02, C08,
C14 og C25 gir eksakte lagrede datofelt der de finnes. Dokumentobjektets
årsserie med overordnet dato er ikke objektets egen eksakte dato.
Heluttrekkstall fordeles ikke. Manglende eldre binding vises som
utilgjengelig; ingen automatisk rekjøring. Syntetiske resultatfiler
dekker manglende, feilede, tomme og endrede grunnlag; lokal faktisk
XML-lesefeil må fortsatt undersøkes i Work. Native akseptanse åpen.

**QA-06 – gruppevurdering (GROUP-01–03):**

- Kartlegg A12/A13, grupperingsidentitet, 20-grense, A32/A33 og
  rapport. Eier må godkjenne eventuell ny beslutningskontrakt.
  Vis eksakt scope, kilde/revisjon, test/kategori, antall og
  grunnlag før bekreftet lagring.
- Behold sporbarhet til eksakte funnidentiteter, individuelle
  vurderinger og uavklarte funn. Ingen skjult overstyring,
  auto-godkjenning eller scope-fallback. Test større populasjon,
  blandet status, avbrudd/delvis feil, revisjonsendring, gjenopptakelse.
- Gjenbruk ledger og rapport om mulig. Ikke bare øk GROUP_LIMIT.
  Ved utsettelse av ny kontrakt må eier eksplisitt avgrense release
  og dokumentere eksisterende arbeidsmåte og begrensning.

**a32 implementert innen eksisterende beslutningskontrakt:** Maks. 100
hittil uvurderte forekomster per eksplisitt bekreftet pulje, ikke
begrensning på hele gruppens størrelse. Neste pulje velges i stabil
kildesortering. Forhåndsvisning viser omfang, revisjon, antall valgte
og gjenstående, alle funn-ID-er; lange detaljtekster kan avkortes.
Sperre ved uavklart arkivdelkobling i valgt pulje eller endret medlemskap,
total/revisjon. Bevarer kun `requires_clarification` som gruppehandling,
med individuelle A13-hendelser og uendrede rapportvalg. Work-skrivelås
for nyere A13-skrivere; atomisk hendelsespublisering. Stopp før eller
mellom hendelser; allerede publiserte hendelser beholdes, ingen automatisk
videreføring. Syntetisk 10 000-funnspopulasjon, blandede statuser,
rapportprojeksjon, endring, delvis feil, lås og fortsettelse testet.
Eldre samtidige DWM-versjoner respekterer ikke den nye låsen og må
ikke skrive samme Work parallelt. Full native test og praktisk
ytelse på stort Work gjenstår. Eventuell gruppeaksept/varig
gruppebeslutning er ikke implementert; eieravgrensning før release åpen.

**QA-07 – sluttakseptanse:** QA-03/04/08/09 og funksjonell QA-12 er releaseblokkerende. Rapport- og vurderingsløpet i QA-08/09 krever særskilt praktisk delakseptanse.
Gjennomfør QA-01–06, MP-08/12/13 og tidligere åpne praktiske punkter
eller dokumenter eksplisitt avgrensning godkjent av eier. Windows med
minst to jobber, nye/eldre Work, store uttrekk, faktiske skjermstørrelser,
rapporter og normal avslutning. Full test.bat på siste alpha og release,
docs-layout og releasegate. Ikke erklær release på syntetisk test alene.

## v0.3.1-a23 – oppfølging av MP-06/08/12/13

- PUID: eksisterende A29 skal åpnes direkte fra verifisert Work,
  også uten Source. Statistikk-reservevisningen må ikke forveksles
  med MIN/MAX. Behovsstyrt klargjøring, avbrudd og klar årsak.
  A265 i nye profiler beholdes. Ingen ny teknisk kontroll.
- Perioder: synlig inngang fra trinn 5 og 7 til trinn 6 med stolpediagram,
  separate datofelt, start/slutt per uttrekk og arkivdel, felles
  periodeeditor og eksakt A33-status. Observasjon på årsnivå er ikke
  faglig godkjenning. Implementert i delta; native GUI og full test åpen.

## Masterplan – ferdigstilling v0.3.1 (2026-12-15)

Se [målbilder og detaljkontrakt](../design-reference/noark5/PRODUKSJONSLINJE-OG-FAGLIG-GJENNOMGANG.md).
Prioritering i [roadmap](../TODO-ROADMAP.md). FR/EW og historiske krav beholdes.

| ID | Inkrement / leveranse | Ferdig når |
| --- | --- | --- |
| MP-01 | a12: målbildet, dobbeltklikk nivå i trinn 5 | Nivå 1–8 åpner riktig område, 9 åpner PUID, arkivdel dobbeltklikk beholdes; ingen ny kontroll, feil jobb/rapport avvises. Syntetiske mål og roadmap finnes i repo. Committet/pushet c93482f55e; native akseptanse gjenstår. |
| MP-02 | a13: fast strukturmeny 0–9, nivåtilpasset helhetsoversikt | Implementert: fast meny, nivåspesifikk utvelgelse av eksisterende målerader, Forrige/Neste 0–9; full måleverdiliste og objektleser beholdes. Akseptanse: alle nivåer, scope, splitter/DPI og null funn ≠ godkjent. |
| MP-03 | a13: tematisk Analyse som fri arbeidsbenk | Implementert: aktiv Analyse-klasse med eksisterende seks temaer, diagram, PUID MIN/MAX, DAKM, søk/filter/detaljer; direkte inngang, revisjonskontroll og entydig arkivdel fra trinn 6. Enter i trinn 5. Akseptanse: åpne/lukk begge veier, test spesialistfunksjoner og videre tastaturnavigasjon. |
| MP-04 | a14: prioriterte funngrupper i Avviksveien | Implementert i a14: kildegrad og statusantall, treff/total, egen prioritet, valgfri videre etter bekreftet lagring. Gruppeavklaring 1–20 nye direkte arkivdelbundne funn (historisk a14; a32 utvider til puljer på 100), forhåndsvisning og individuell journalføring. Akseptanse: filtrering, prioritering, delvis feil, ingen automatisk aksept, store grupper og sidegrenser. |
| MP-05 | a14: felles vurderinger og fremdrift | Implementert i a14: samme KS-register fra begge veier og direkte KS-inngang fra Analyse (tematiske merknader beholdes separat). Fortsett viser rapportbundet bokmerkekandidat, verifiserer ved åpning. Ferdig vurdert, avklaring, ny og kravdekning skilles. Akseptanse: omfang/revisjon, gjenstart og delt status på Windows. |
| MP-06 | a15: periode, journal og sammenheng | Implementert i a15: perioder og separate årsserier fra lagret rapport; journaltyper, løpende/offentlig journal, avskrivning, skjerming/gradering og endringslogg fra A46. Kilder og hull synlig; kontrollmatrise alle nivåer og direkte Analyse. Akseptanse: manglende år ≠ 0, avvikende perioder, arkivdelbinding, kilde/retur og Windows. |
| MP-07 | a16: samlet vurdering | Implementert i a16-delta: A33-status, restpunkter og hovedtall, navigasjon til KS/perioder/registreringer, eksakt rapportbinding, eksisterende frosset forhåndsvisning/eksport og depoteditor. Tillegg: Periode og antall med diagram/tabell/sum per serie. Akseptanse: samtlige omfang, beslutning/rapport på samme revisjon, ukjent grunnlag, retur, visuell tilpasning og Windows. |
| MP-08 | a17+: stabilisering/releaseport | a17 levert i delta: kompakt status med full A33-visning som valg, omfangssikker filtrering og lagringsvern, konkrete restpunktsinnganger, årssummer/kilde i alle visninger. Gjenstår full test.bat på kandidat og release, praktisk Windows-test for nye/eldre Work, store uttrekk, 2+ jobber, omfang, lukking/gjenstart, avbrudd, PUID/KS, rapport og skjerm/DPI. Se GUI-ToDo for akseptansematrise. |
| MP-09 | a18: nivåvis praktisk akseptanse | Levert: start på 0, neste fra 9 til 7, dobbeltklikk på aktivt nivå / målerad, lesbar verdi, avgrensede andeler, arkivdeldetaljer, PUID-versjon, referansetallforklaring. XPath not(text())-rettelse med lxml-paritet. Gjenstår native akseptanse, klassifikasjonssystemenes komplette liste via objektindeks og avstemming av historisk journalstatus/PUID. |
| MP-10 | a19: direkte strukturvurdering | Committet/pushet 0cb74fe2c2: nivå og entydig kildebundet målerad i trinn 6; samme editor/status og historikk for eksisterende objekt/egenskap. Rapport-/kilde-/omfangsbinding og separat fremdrift. KS bruker uendret felles KS-register; ingen ny database. Åpent: native akseptanse, direkte vurdering av ikke-kildebundne og tverrgående visninger (bruk nivå/objekt/Analyse). Rapportintegrasjon levert i a20. |
| MP-11 | a20: samlet rapportintegrasjon | Implementert i delta: aktuelle nivå-, målerad- og objektvurderinger i A32/A33 med kilde og status, separat fra KS, mottakervalg og frosset rapport. Åpne/sperrede restpunkter og semantiske knapper; a20-r02: identisk profiltilpasset Forrige/Neste i hoved- og spesialistvinduer. Akseptanse: Windows, mottakerutvalg/eksport, endret kilde/revisjon, omfang, eldre objektmerknader, tema/DPI og retur. Committet/pushet 2939b3a845; 6 292 tester, 6 183 bestått, 109 hoppet over, 0 feil. |
| MP-12 | a21: sluttføring og releaseport | Implementert i delta: profiltilpasset PUID-/spesialistinngang, retur til faktisk foregående arbeidsflate i trinn 5–7, syntetisk ende-til-ende-regresjon. Ingen nye kontroller eller ny vurderingsmodell. Native Windows-akseptanse etter GUI-ToDo, full test.bat på kandidat og release. Ved feil: avgrenset rettelse før release. |
| MP-12-r02 | Praktisk rettelse a21 | Reduser fargebruk: ordinær Utforsk objekter, Dokumentreferanser, Analyse og strukturveiens footer-snarvei; PUID MIN/MAX i navigasjonsfarge. Behold eksakt objektinngang, direkte hierarki og globalt nivåbytte i samme omfang; ved tomt resultat forklar indeks versus rapport, ingen fallback. Eksplisitt ny indeks med bekreftelse. Faktisk Work-årsak og native akseptanse gjenstår. |
| MP-13 | a22: samlet vurdering mot målbildet 17 | Implementert i delta: heluttrekksvalg, ni temaer, eksakt uavklart A33-populasjon i låst GuidedReview, individuell vurdering via eksisterende ledger, restpunktretur, lagret konklusjon og uendrede A19/A32/A23-sperrer. Åpen: praktisk ende-til-ende-akseptanse, native GUI og full test.bat. [Vurdering](../design-reference/noark5/MASTERPLAN-STATUS-OG-SLUTTAKSEPTANSE.md). |

MP-02/03 committet/pushet 8078816aca; MP-04/05 committet/pushet 7d5f3ed086. MP-06 committet/pushet 9ae8f66318. MP-07 committet/pushet 9ed185ecdd; 6 266 tester, 6 162 bestått, 104 hoppet over, 0 feil. Praktisk native akseptanse gjenstår. MP-08 påbegynt i a17 (verifisert 655300b78e), videreført i a18-delta, ikke avsluttet. Ingen tidligere uferdige krav oppheves.


## Trinn 6 – stabilisering v0.3.1-a11 (2026-12-15)

| ID | Oppgave / leveranse | Akseptanse |
| --- | --- | --- |
| FR-01 | Én inngang på hvert nivå: objektleser 1–8, Dokumentreferanser på Dokumentobjekt, PUID på Dokumentfil. | Ingen doble PUID-knapper; MIN/MAX, filvalg, kopiering og KS beholdes. |
| FR-02 | Retur fra eksisterende PUID til samme steg, nivå, omfang, tema og funnvalg. | Ingen opprykk til Dokumentobjekt eller ny lesing ved ren retur; endret register/KS oppdateres. |
| FR-03 | A210-tall i Alle hovedområder og Dokumentfil. | Eksakt inventaromfang; ikke hele uttrekkets antall på valgt arkivdel. |
| FR-04 | Initial PUID-grupper og RAF leses i eksisterende worker; unngå dobbel gruppeoppdatering. | Synlig fremdrift mens lesing pågår, ferdigpanel bort, korrekt splitter; mål svartid med stort Work. |
| FR-05 | Ekte maksimering før modal åpning, behold Qt-ankring for dropdown; avvent ferdig signal ved lukking. | Ingen tom tittelstripe, popup på riktig skjerm, ingen feil ved gjentatt åpning/lukking. |
| FR-06 | a18 erstatter a11-start: Neste og trinn 6 starter ny strukturgjennomgang på 0. Oversikt; eget valg i trinn 5 for å fortsette. | Gammel posisjon, omfang og filtre påvirker ikke ny start; Fortsett gjenbruker revisjonsbundet posisjon; uten lagret posisjon start på 0. Oversikt. Ingen endring i KS-vurderinger. |

Implementert for utprøving. Native Windows-akseptanse (inkl. flerskjerm,
store jobber, avbrudd, MIN/MAX og gjenstart) gjenstår. Ingen ny testmotor
eller endring av Source. Periode/journal a15 og samlet vurdering a16 iht. gjeldende roadmap.

## Prioritert etterarbeidsbacklog – v0.3.1-a10 (implementering og restpunkter)

Gjeldende prioritering: [roadmap](../TODO-ROADMAP.md). Teknisk plan:
[etterkontroll og evidensavhengigheter](../workflow/ETTERKONTROLL-OG-EVIDENSAVHENGIGHETER.md).
Status etter a10:
- EW-01/03: A265 integrert i nye DWM-profiler med A140; eldre plan beholdes.
- EW-04/05: A29 klargjøring og eksakt A210-binding, verifisert Work-oppslag.
- EW-02/06: delvis; historisk A265-status og eksisterende fase/filantall,
  preflight og avbrudd. Felles statusmodell på tvers av produkter gjenstår.
- EW-07: målrettede automatiske tester; representativ ny komplett kjøring,
  Windows og praktisk akseptanse gjenstår.
- EW-08: åpen; auditér andre eksisterende produkter før ny funksjonalitet.

| ID | Oppgave | Akseptanse |
| --- | --- | --- |
| EW-01 | Kartlegg faktisk aktiv kjede og registrer nødvendige avledede produkter per profil og omfang. | Gjenbruk A210–A260, A29, aftercare og indeksstatus. Ingen dobbeltmotor eller ny deljobb-ID uten begrunnet valg. |
| EW-02 | Felles lesende klargjøringsstatus på valgt jobb/revisjon. | Skiller ikke valgt, manglende, historisk/uverifisert, klar, delvis/stoppet, utdatert, ugyldig og sperret. Ingen skjult bygging ved åpning. |
| EW-03 | Knytt A29 til godkjent plan for ny full kontroll med relevante kilder. | Når nødvendig evidens finnes og er kompatibel, er register klart før gjennomgang. Ved avbrudd/mangler vis separat etterarbeidsstatus, ikke feilaktig klar. Valg/profil og ressursgrenser respekteres. |
| EW-04 | Selektiv klargjøring av tidligere Work. | Vis hva som finnes, hva som mangler og hva som faktisk må leses/bygges. Bruk eksisterende resultater uten ny test; bekreft tids-/ressurskrevende arbeid. |
| EW-05 | Verifiser kilde- og revisjonsbinding før gjenbruk, invalider bare avhengige produkter. | Eksakt valgt A210, UID, Source/Work, manifest, SHA, modell, omfang og relevant revisjon. Behold historikk/KS; ikke kryss jobb eller versjon ukritisk. |
| EW-06 | Felles fremdrift, preflight, avbrudd og logging. | Gjenbruk aktivitets- og preflight-tjenester; klart resultat etter kjøring, ingen blank visning, ingen falsk prosent, ingen ufullstendig publisering. |
| EW-07 | Testmatrise automatisk og praktisk. | Ny kjøring, eldre Work, gjenbruk, ulik/manglende/tuklet kilde, omfang, avbrudd, flere jobber, storfil, lukking/start og native Windows test.bat. |
| EW-08 | Auditér øvrig avledet grunnlag (A37, A46, KS mv.). | Registrer eksisterende produsent/forbruker, avhengighet og behov; ikke innfør blanket automatisk bygging. A270/A280 forblir valgfrie. |

Videre inkrementer følger gjeldende roadmap; historiske krav nedenfor består. Ikke marker
fremtidige funksjoner som levert før kode, tester og akseptanse er bekreftet.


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
- Ren gjenstart rapportert bekreftet etter a8-r04. Behold avslutningslogg og
  eksisterende Qt-livssyklusrettelser, og test på nytt med a9.

**Videre plan (oppdatert):** Se [gjeldende roadmap](../TODO-ROADMAP.md).
Native Windows-akseptanse gjenstår. Ingen automatisk depotgodkjenning.

## v0.3.1-a8 – struktur, metadata og relasjoner

a7 er committet og pushet på `dev-0.3.1-alpha`
(`8a645a0da6b93c059810da1a7902682d4cd6711d`). a8 viderefører trinn 6:

- Krav og dekning: versjonsbundet direkte XSD-feltreferanse for nivå 1–8,
  inklusive kjente spesialiseringer og arv, valg og min/maks; separat
  eksisterende delvis verifisert kravregister og individuelle testutfall.
  Ikke automatisk kobling mellom måling og normativt krav. Arkivdelsomfang
  arver ikke heluttrekkets testutfall.
- Utforsk objekter: gjenbruk av A37-indeks og sidevis hierarki, typer/status,
  system-ID og direkte metadata. Valgt objekts egenskaper kan merkes med
  vurdering og kommentar i eksisterende rapportbundne A4-register;
  filter og forrige/neste per egenskap. Tverrgående statusfilter for alle
  objekter og integrering av strukturfagstatus i samlet rapport gjenstår.
  Ingen ny faglig database.
- Eksplisitt, avbrytbar lesing av arkivstruktur.xml verifiserer direkte
  forekomstantall for ett valgt objekt mot eksisterende kildehash.
  Ingen ombygging av indeks eller ny hovedkontroll. XSD-valg, datatype,
  rekkefølge, alle sammensatte og gjentatte referanser er ikke kontrollert.
- Dokumentobjekt: deklarert størrelse mot filstat, valgfri hash for én
  entydig dokumentfil, lagret A29-identifikasjon der eksakt kobling finnes.
  Formatnavn/PRONOM sammenlignes ikke automatisk; valgt formatprofil a7
  beholdes. Manglende grunnlag er ikke null avvik.

**a8-r02 – praktisk forbedring av trinn 6:**
- Strukturorientert vei viser innhold og metadata direkte per nivå og omfang.
  Rapportens hovedtall og arkivdelidentitet er tilgjengelig også uten
  KS-indeks; lagrede A46-måleverdier og grupper vises i samme arbeidsflate.
  Tema-filter og flyttbar detaljdeling; funn og vurderinger i egen fane.
  Avviksorientert vei åpner funnlisten direkte med eksisterende vurderingsfilter.
- Krav og dekning skiller XSD-referanser, verifiserte krav og dokumenterte
  kontrollutfall. XSD-felt uten testkobling er ikke bevis på manglende
  kontroll. Kategoriantall vises, testutfall foretrekkes ved reelt grunnlag.
- Store eksterne analysefiler og normaliserte Arkade-resultatfiler
  strømleses over eksisterende 32 MiB-grense. Kun seleksjonsbinding og
  avgrensede testoversikter beholdes; SHA-256 av faktisk resultatfil
  kontrolleres. Delresultater forblir i evidensen; ingen ny kontroll,
  normative konklusjoner eller endring av formatprofil.
- Akseptanse: nivå Arkiv skal vise innhold selv med null KS-funn; bytt
  nivå/omfang, undersøk detaljer, bytt til funn og tilbake. Kontroller
  Krav og dekning med stor Arkade-fil, avbrudd og manglende grunnlag.
  Native Windows/PySide6 og ekte store uttrekk gjenstår.

**a8-r04 – PUID og avslutning:**
- Trinn 6 gjenbruker den aktive A46/A4/A5-PUID-arbeidsflaten (MIN/MAX,
  PUID-/filfiltrering, filevidens, merknader, utkopiering, supplert oversikt),
  ikke den tidligere separate a7-tabellen. Dokumentfilens Utforsk objekter
  og PUID / formatprofil åpner samme vindu. Ved behov kan eksisterende
  dokumentregister klargjøres etter eksplisitt bekreftelse.
- Tillegg i eksisterende hovedtabell: KS-status og KS-filter, begrunnelse
  i detaljverktøytips og direkte redigering i den felles KS-dialogen.
  Vurderingen lagres med eksisterende eksakt funnidentitet og rapportflagg;
  separate fil-/samlingsmerknader forblir uendret. Arkade PRONOM-observasjoner
  og Siegfried-filer er forskjellige antallsgrunnlag. Bare eksakt PUID-kategori
  i hele uttrekket og valgt Nasjonalarkivet-profil kobles; ukoblet grunnlag
  er ikke vurdert som fravær av avvik. Arkivdel og historisk RAF får ikke
  heluttrekkets KS-status.
- Qt-konsollbroen frakobles ved aboutToQuit, ikke fra QObject.destroyed;
  kjøreplanleggeren fjerner sine filtre og bruker lagret viewport med
  levetidskontroll. APP_SHUTDOWN og historiske varsler beholdes.
- Akseptanse: åpne PUID fra trinn 6, prøv MIN/MAX, filtre og filvisning;
  lagre og gjenåpne samme KS-funn, sjekk avgrenset omfang og historisk RAF.
  Kvitter gammelt avslutningsvarsel, lukk normalt og gjenåpne to ganger.
  Native Windows/PySide6 og ekte uttrekk må verifiseres.

**Historisk plan (erstattet av gjeldende roadmap):** a9 deklarert/observert periode, årsfordeling, journaler,
avskrivning, skjerming og endringslogg, samt utvidelse av kravkoblinger og
referanseavstemming. a10 samlet gjennomgangsdekning, restpunkter,
innarbeiding av objekt-/egenskapsvurderinger i faglig rapportgrunnlag og
trinn 7. Ingen automatisk depotgodkjenning. Windows-/Qt-akseptanse av
a8 med store uttrekk gjenstår.

## v0.3.1-a7 – dokumentkjede, referanser og formatvurdering

a6 er committet og pushet på `dev-0.3.1-alpha`
(`0ad92b7e79f4f29600ccbb8745bab978ef8d7177`).
a7 viderefører trinn 6 uten ny teknisk kontroll eller separat faglig register.
Windows-klientakseptanse av a7 gjenstår.

- **a7-r04:** Skalerbart avslutningsvarsel og Applogg med autojustert,
  flyttbar vertikal splitter; fire Qt-filtre og deres timere frakobles
  ved faktisk avslutning. Implementert; native Windows-akseptanse gjenstår.
- **a7-r02:** Lokal avslutningsdiagnostikk i Applogg (APP_SHUTDOWN),
  Python-/Qt-feil under lukking og avslutning, kvitterbart varsel ved
  neste oppstart. Ingen endring av fagstatus, Source eller Work.
  Native Windows-test av lukking og gjenåpning gjenstår; native krasj
  og direkte konsollutskrift utenom hookene er ikke garantert fanget.

- **Dokumentbeskrivelse → dokumentobjekt → dokumentfil:** samlet opptelling
  med riktig omfang. Objekter og filer er ikke én-til-én; antallsdifferanse
  er ikke i seg selv et avvik. Måleverdier/typer bruker lagret dokumentgrunnlag.
- **Filreferanser:** A29-status og antall absolutte stier, manglende
  inventarmatch, tomme referanser og samlede observasjoner vises inline.
  Gjenbruk verifisert lagret A29, ingen automatisk bygging; ved fravær kan
  brukeren uttrykkelig klargjøre A29. Kategorier, XML-linje, objekt-ID og
  beskrivelse-ID via eksisterende sidevis referansedialog. Merknad/avvik
  registreres i eksisterende KS. Arkivdelfilter bruker bare entydig ID;
  observasjoner uten sikker tilordning beholdes i heluttrekket.
- **PUID / formatprofil:** egen ryddig tabell med PUID, navn, versjon,
  antall filobservasjoner, resultat mot valgt datert Nasjonalarkivet-profil
  og separat KS-status. Sortering og filter; åpne den eksakte eksisterende
  KS-posten for vurdering/kommentar. Akseptert PUID er ikke depotgodkjenning.
  Tabellen gjelder hele uttrekkets SHA-bundne PRONOM-statistikk; ikke
  arkivdeltall eller nødvendigvis unike filer. Historisk RAF separat.
- **Dekning:** skille mellom ingen lagrede funn i valgt kildestatus/omfang,
  eksisterende funn skjult av filter, og manglende eller delvis
  kontrollgrunnlag. Kontrollmotorenes tilgjengelighet er ikke full
  kravdekning per hovedområde. Manglende A29 er aldri null avvik.

### Historisk revidert plan a8–a10 (erstattet av gjeldende roadmap)

| Milepæl | Hovedprioritering | Gjenstående arbeid |
|---|---|---|
| a8 | Struktur, metadata og relasjoner | Nivå 1–8 med typer/statuser, spesialiseringer, obligatoriske felt, kardinalitet, system-ID og referanser. Første versjonsbundne krav-/dekningmatrise med dokumentert testutfall eller ikke kontrollert. Faglig vurdering per objekt/egenskap. Dokumentobjektets størrelse/hash/format mot faktisk evidens (ikke automatisk ny fulltest). |
| a9 | Periode, journaler og avstemming | Deklarert/observert periode, årsfrekvenser, løpende/offentlig journal, avskrivning, skjerming, endringslogg og videre kontrollmatrise. Kartlegg ukoblet/manglende evidens. |
| a10 | Samlet faglig vurdering | Felles gjennomgangsdekning, restpunkter, KS-rapport og beslutningsgrunnlag i trinn 7. Ingen automatisk depotgodkjenning. |

Eksisterende spesialistvisninger beholdes i Avansert modus. Neste
prioriteringer kan justeres etter klienttest. A280-kontrollpunkt og
A270-indeks skal ikke endres av denne gjennomgangen.

## Historikk: v0.3.1-a6 – masterplan for Enkel og Avansert modus

a5 er committet og pushet (ee4ad2e5f81f2d823baa07720924afb3b0b2a094).
a6 innfører en veiledet faglig arbeidsflate; ingen ny kontrollmotor eller
nytt vurderingsregister. Praktisk Windows-akseptanse gjenstår.

| Enkel modus | Formål |
|---|---|
| 1. Velg uttrekk | Source, identitet, info.xml, legg til/finn flere uttrekk når ikke kjøring. |
| 2. Arbeidsmappe | Work, lagring og binding til Source. |
| 3. Kontroller / kjør | Kontrollvalg, fremdrift, kjørelogg, Kjøredetaljer og valgfri indeksering. |
| 4. Oversikt | Teknisk status, Source/Work/kjøring, jobbliste. Ikke faglig godkjenning. |
| 5. Uttrekksoversikt | Identitet, omfang, arkivstruktur, arkivdeler, dokumenter/formater, kvalitet/avvik og KS/rapporter. |
| 6. Faglig gjennomgang | To arbeidsveier, struktur og funngrupper, felles KS-status, arbeidsrekkefølge og fortsett senere. |
| 7. Samlet vurdering (planlagt) | Faglig sammenfatning, KS, rapporter og depotbeslutningsgrunnlag. |

Trinn 5 er en innfelt arbeidsflate i hovedvinduet, ikke en startknapp
eller returside. Den maksimeres første gang uten lagret preferanse; vindusgeometri og
maksimering huskes separat i klientinnstillingene. Lukk uttrekksoversikt
returnerer til trinn 4; Startside, Avansert modus og trinn 1–4 gjenoppretter
ordinær geometri. Den vanlige automatiske vindustilpasningen beholdes. Layouten omflyter med tilgjengelig
bredde og effektiv skriftstørrelse, fra vertikalt oppsett til sideplasserte
tabeller og fire kort i bredden. Underordnede arbeidsflater returnerer til
samme oversikt; Spesialistvisninger er én sekundær meny nederst.
Kjøredetaljer forblir i trinn 3; Funnvurdering hører til kvalitet/avvik.
Finn flere Noark 5-uttrekk tilbys i Source/valg når kjøring ikke pågår,
ikke som en generell oppfordring på ferdig kontroll. Behold gamle
spesialistvisninger og innganger i Avansert modus, felles Work, jobbliste
og evidens. Ikke fjern funksjonalitet for å forenkle Enkel modus.

Trinn 6 åpnes direkte fra trinn 5 (og via Neste); en egen maksimal
faglig dialog låser valgt jobb og avsluttes tilbake til trinn 5, uten
mellomside. Velg arbeidsvei, omfang, hovedområde, kildestatus, fagstatus
og rekkefølge. Strukturløypen har Forrige/Neste område, måleverdier på
forespørsel og eksisterende objektutforsker med valgt arkivdel/nivå.
Avviksløypen viser grupper først, enkeltposter sidevis. Samme funnnøkkel
og eksisterende a13-vurderingsregister brukes begge steder. Hopp over
skriver ingen fagdata. Filter, side og valgt funnnøkkel huskes lokalt per
jobb og rapport-/indeksrevisjon, ikke ved endret grunnlag. Fremdrift
teller KS-funnposter med vurdering, ikke gjennomgåtte arkivobjekter.
Ingen gruppegodkjenning i a6; status for funnfrie objekter og samlet
vurderingsdekning planlegges videre. A29 og de eldre fagvisningene
beholdes som spesialistinnganger. Full kravdekning kan ikke utledes av
null funn; full krav-/dekningmatrise er videre arbeid a7–a9.
Praktisk a6 viser navigasjon og lagrede formatfunn, men delvis grunnlag og
tomme nivåer er ikke faglig akseptanse. a7–a9 skal vise nyttige måleverdier
og dekning direkte, med tydelig skille mellom manglende grunnlag, ingen
funn og ikke vurderte funn. Dokumentfilvisningen skal skille funnposter
fra antall berørte filer og gjøre PUID, format og antall særskilt lesbare.
r04 retter Qt-navnekollisjon i vindusplasseringen; klientretest gjenstår.

Formatgrunnlag: valgt datert Nasjonalarkivet-profil styrer aktive KS-funn fra
den SHA-verifiserte, valgte Arkade PRONOM-statistikken (alle PUID-er, ikke
bare historisk ugyldige). Akseptert PUID utløser ikke RAF-avvik; ikke-listet
og uidentifisert PUID gir faglig avklaring under Dokumentfil, ikke automatisk
Noark-feil. Historisk RAF og gamle vurderinger er uendret og kan fremdeles
leses i historisk kontekst. Profil-ID/hash og kildereferanse følger aktivt
grunnlag, sideindeks og KS-eksport. Uten entydig PRONOM-grunnlag vises det
som utilgjengelig; ikke som null avvik/godkjenning.

Videre klientverifikasjon fra a5: Windows/DPI, valgt jobb ved skifte, lesing av
representative store uttrekk og historiske Work, sammenligning av profilens tellere og KS-rapport.
Native Windows-verifikasjon av responsiv layout, jobbskifte og
retur fra underordnede visninger, separat vindusminne og retur til
ordinær geometri gjenstår. Forenkling av tunge
spesialistflater er videre arbeid. DWM/Siegfried-only dekning, profilbruk i øvrige eldre tekniske
eksporter (inkl. historisk A260) og eventuelle supplerende PUID-vurderinger
må avklares uten å blande eller dobbelttelle kildeinventar. A270/A280 er
valgfritt etterarbeid og skal ikke startes for å åpne oversikten.

## Prioritert valideringsløp – v0.3.1-a4 og videre

- a4: Integrert avviksvisning per Noark-hovedområde, kildebasert ruting, separate A29-observasjoner og direkte eksisterende KS-vurdering. Praktisk Windows-akseptanse gjenstår.
- a5 avsluttet og pushet; a6 veiledet gjennomgang implementert for utprøving. a7–a10 planlagt.
- A280: kontrollert avbrudd og verifisering av bevart kontrollpunkt rapportert bestått; gjenopptakelse etter ny oppstart, fullføring og nytt forsøk gjenstår.
- 18 kjente baseline-testfeil følges opp separat, uten å erklære grønn preflight.

| Milepæl | Planlagt hovedleveranse | Akseptanse / avgrensning |
|---|---|---|
| a5 | Felles uttrekksoversikt og enkel navigasjon; profilbasert KS | Windows-akseptanse, arkivdeler, faglig grunnlag og tydelig historisk evidens. |
| a6 | Veiledet faglig gjennomgang | Struktur-/avviksvei, eksisterende KS-status og kommentar, grupper, filtre, rekkefølge, sidevis navigasjon og klientlokal posisjon. Start med eksisterende kontroll-/dekningsstatus, ikke ny normativ regel. |
| a7 | Dokumentkjede og formatprofil | Dokumentbeskrivelse/objekt/fil, referanser inkl. absolutte stier, format/størrelse/hash mot verifisert evidens, tydelig A29 og krav-/dekningmatrise per versjon. |
| a8 | Arkivstruktur, metadata og relasjoner | Spesialiseringer, typer, statuser, obligatoriske felt, kardinalitet, standardverdier, system-ID, referanseintegritet og objektvurdering. |
| a9 | Periode, journaler og endringslogg | Årsfordeling, deklarert/observert periode, løpende/offentlig journal, avskrivning, skjerming og avstemming av faktisk metadata. |
| a10 | Samlet faglig vurdering og rapportering | Gjennomgangsdekning, KS-rapport og beslutningsgrunnlag i trinn 7; ingen automatisk depotgodkjenning. |


## Dokumentreferanser – v0.3.1-a3 (2026-12-14)

- Implementert A29-detaljer for dokumentreferanser, synlig under 0/8/9 med
  manuell KS-registrering. Operativ avstemming, ikke ny normativ test.
- Gjenstår: praktisk verifikasjon med representative Windows-uttrekk; avstemming mot Arkade 5,
  dekningsmatrise for normative krav per versjon, automatisk KS-integrasjon
  og øvrige dokumentbeskrivelse-/dokumentobjektkontroller.

## A280 og Enkel modus – v0.3.1-a2 (2026-12-14)

- [x] Avgrensede lesefeil, forsøk, transaksjonell status og valgt nytt
  forsøk; bevar binding, øvrig FTS og stoppvern.
- [x] Synlig jobblisteåpning på alle fire trinn.
- [ ] Praktisk Windows-test av eksisterende Work, filtilgang,
  gjenopptakelse, dokumentdekning, forsøkshistorikk og nytt forsøk.
  Ingen bekreftet konkret årsak til klientens tilgangsfeil.

## A280-kontrollpunkt – v0.3.1-a1 (2026-12-14)

- [x] Samme effektive standardpolicy gir samme A280-revisjon.
  Beregn eksakt eldre alternativ og behold kontrollpunkt etter verifisering.
  Sperr automatisk nybygging ved uforenlig eller ukjent eksisterende indeks.
- [ ] Verifiser faktisk klientkontrollpunkt på konsistent Work-kopi.
  Test Windows, SQLite-sidefiler og flytting separat; ikke anta portabilitet.
  Utvid felles indeksdiagnostikk og revisjonsvalg ved flere generasjoner.

## Releaseovergang v0.3.0 (2026-12-14)

- [x] Samle a1–a35 i ordinær release med uendret funksjonalitet ved
  selve versjonsbyttet. Se [releasenotater](../RELEASE-v0.3.0.md).
- [ ] Full `test.bat` på sluttversjon og praktisk Windows-akseptanse.
  Utestående punkter nedenfor videreføres uten automatisk lukking.

## Rettet dialogkontrakt og lokal feilstakk – v0.3.0-a35 (2026-12-14)

- [x] Konkret Qt-kollisjon i wait_dialog identifisert i a34-koden.
  Bruk native QWidget-metode fremfor instansattributt; behold én eierkjede.
- [x] Utvid eksisterende lokal journal, korrelert stack og avgrenset
  teknisk eksport; lokal meldingsdetalj bare i kontrollert GUI-feil.
- [ ] Verifiser faktisk klikk og prosessavbrudd på Windows, store historikker
  og A280 alene etter ordinær preflight. Mål praktisk fremdrift og
  restart/fortsettelse, ikke anta resultat. Behold global diagnostikk,
  historikkpaginering og klientflytting som oppfølging.

## Synlig indekskvitteringsrespons og Applogg – v0.3.0-a34 (2026-12-13)

- [x] Avgrenset leser beholdes; spor knappetrykk, sperre, valg,
  prosessoppstart, første signal og avslutning i eksisterende klientlogg
  med forsøks-ID. Vis konkret feilfase og teknisk årsak uten rå IPC/traceback.
- [x] Lokal applogg direkte tilgjengelig også før jobbliste-/Work-tilgang.
  Ingen ny kobling til PREMIS eller endring av arkivkontroll.
- [ ] Praktisk Windows-akseptanse for klikk-til-leser og applogg;
  konkret a33-feilårsak, A280-ytelse og øvrige indeksakseptanser gjenstår.

## Indekskvitteringer og sikker A280-fortsettelse – v0.3.0-a33 (2026-12-13)

- [x] Separat, avgrenset og avbrytbar lesing av historiske tekniske
  A270-kvitteringer med eksakt valgt Work-UID, tydelige faser og
  tillattfeltbasert lokal eksport. Ingen full indeksverifisering ved
  kvitteringsvisning; obligatorisk verifisering ved bruk/start beholdes.
- [x] Syntetiske checkpointregresjoner: avbrudd under filbehandling og
  lagring, rollback, samme revisjon uten dobbelt ekstrahert dokument,
  ny revisjon ved endret Source/policy, trygg initial SQLite-publisering.
- [ ] Praktisk Windows-test før lang A280-kjøring; verifiser status og
  avbrudd/fortsettelse på samme klient. Kartlegg virkelig I/O-flaskehals,
  målt ytelse og dokumentdekning. Flytting til annen klient gjenstår.
- [ ] Utsett multiprosessering av indeksbygging til måling dokumenterer
  gevinst; a33 isolerer bare den skrivebeskyttede kvitteringsleseren.


## Observerbar og avbrytbar indeksforhåndskontroll – v0.3.0-a32 (2026-12-13)

- [x] A280 alene: lesende preflight med én planbundet dokumentinventering,
  fase- og tidssignaler rundt SHA-256, SQLite, inventar, anslag, diskplass
  og historikk. Eksisterende Source- og Work-binding og uavhengig ny
  kontroll før skriving beholdes. Ingen automatisk ny hovedkontroll.
- [x] Historiske observasjoner vises uten å hevde ny verifisering. Aktuell
  fullintegritet kontrolleres eksplisitt eller ved faktisk bruk/kjøring.
- [x] Avbrudd modelleres som forespurt frem til tråden har sluttet;
  ingen ubegrenset GUI-trådventing. Lokal øktdiagnostikk uten arkivinnhold.
- [ ] Praktiske målinger og akseptanse av A280 preflight, eksisterende
  A270, nettverksdisk, store indekser, avbrudd og Qt-livssyklus. OS-I/O
  kan blokkere kooperativ kansellering; diagnose skal vise ventetid.
- [ ] a33+: profilér kalde/varme lesinger og faktisk sekvensiell
  bygging; vurder trygg gjenbruk og multiprosessering først etter måling.

## Eksisterende indeksgrunnlag og videre plan – v0.3.0-a31 (2026-12-13)

- [x] Verifisering av eksisterende rapportbundet A270 med samme
  objekt-/metadata-lesere som Innsyn. Ingen ny hovedkjøring.
- [x] Status for A270/A280 er separert fra lagret kjørestatus og
  fremtidig ressursvurdering. A280 er fortsatt valgfri, uten scanning
  av dokumentinventar når ingen A280-artefakt finnes.
- [x] Stabil indeksbinding og trygg statusarbeider; lagret historikk
  og ferdig kontrollgrunnlag beholdes. Eksplisitt lokal diagnostikk.
- [ ] Akseptanse på Windows/SMB med faktisk ferdig A270-jobb: bekreft
  dekning per rot-XML-type, oppslag, navigasjon, tidligere feilhistorikk,
  ikke-kjørt A280, gjentatt åpning/lukking, uendret evidens.
- [ ] a32-kandidat: målte faser, kjent/ukjent total, faktisk dekning,
  tid/plass og gjenopptakelse når indeksformatet støtter det.
- [ ] a33-kandidat: multiprosessering etter målt flaskehals, avgrenset
  RAM/I/O, deterministisk referanse, kontrollert SQLite-publisering.
- [ ] a34+: A280, faglig validering/innsyn og rapporter. Tidligere åpne
  punkter beholdes; ingen nye normative Noark-regler foreslås.

## A270 – kapasitet og videre indeksplan (v0.3.0-a30, 2026-12-13)

- [x] Skille samlet radkapasitet fra sikkerhetsgrenser per verdi, sti og
  XML-dybde. Presis grensefeil, batchvis staging og integritetskontroll.
- [x] Viderefør låst jobbplan fra feilet deljobb; behold kontrollgrunnlag
  og tidligere gyldig indeksevidens. Ingen ny A100–A260.
- [x] Lokal strukturert diagnostikk og separat indeksstatus; mål rate
  uten ukjent ETA. Ingen arkivinnhold i teknisk eksport.
- [ ] Praktisk akseptanse: fortsett eksisterende 17/18-jobb med A270,
  bekreft 18/18, søkbart innsyn, uendret Source og kontrollresultater,
  bevart feilhistorikk og mål tid/indeksstørrelse. Test avbrudd separat.

Foreslått videre rekkefølge (revideres etter målinger):

| Versjon | Prioritert oppfølging |
| --- | --- |
| a31 | Implementert indekslivssyklus, integritet, separat indeksstatus og lokal diagnostikk. Praktisk akseptanse gjenstår. |
| a32 | Observerbar A280-forhåndskontroll, tids-/fasespor, avbrudd og historisk hurtigvisning. Praktisk måling og akseptanse gjenstår. |
| a33 | Responsiv historisk indekskvittering og checkpoint-regresjoner for A280. Praktisk akseptanse gjenstår; vurder indeksparallelisering først etter målt flaskehals. |
| a34 | Indekskvittering: klikk-/oppstartsfeil, korrelert applogg og direkte lokal loggvisning. Praktisk akseptanse gjenstår. |
| a35+ | A280-ytelse, flerjobbkjøring, varierte uttrekk og regresjon for innsyn/faglig kontroll. |

Dette supplerer tidligere backlog; ingen utestående punkter lukkes bare
fordi et relatert increment er levert.

Konsoliderte historiske planpunkter fra november 2026. **Historisk diskutert** er ikke lik **implementert eller ferdig testet**. Behold dette dokumentet som varig oversikt; slett først et punkt etter implementasjon, regresjonstest og oppdatert dokumentasjon.

## Felles filinnsyn og dokumentdekning – v0.3.0-a20 (2026-12-12)

- [x] Felles intern visning og verifisert kopilivsløp for støttede typer,
  inkludert dokumentindekstreff, dokumentstatus og registrert evidens.
- [x] Eksplisitt selektiv klargjøring av utelatelser med lagret SHA-256,
  tidligere resultat bevart i samme indeksrevisjon. Ingen automatisk
  omklassifisering eller ny kontroll. Fortsett bruker ordinær A280.
- [x] Dekningssammendrag per jobb/utvalg, ukjent dekning og blokkerte
  oppføringer synlige. CSV per jobb og jobbutvalg, alle filtrerte sider.
- [x] Arkivdel-/nivåfilter med eksplisitte koblingsgrenser, direkte og
  overordnede merknader i Innsyn.
- [ ] Praktisk retest på Windows/SMB, store filer, frakoblet/flyttet
  Source og ekstern programåpning, eksport, retry og gjenåpning.
- [ ] Full rot-XML-/objektrelasjon, samlings-/A50-merknader og felles
  PUID-/avstemmingsnavigasjon; øvrige formater og intern Office-gjengivelse,
  fulltekst/OCR i portabelt innsyn og gjennomgående GUI-paritet.
  Følges opp i a21–22, a31 og a33.

## Ressursplan og indeksstatus – v0.3.0-a19 (2026-12-12)

- [x] Rask eller full vurdering, gjenbruk per jobb/fase, gjenværende
  A270/A280 fra låst plan og kontrollpunkt. Ukjente totalsummer synliggjøres.
- [x] Gjennomgang, automatisk og direkte start i separat indeksarbeid.
  Sperrer og avbrudd er beskrevet i [indeksarkitekturen](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md).
- [x] Lokal historisk observasjon og målinger per kjøring i Work.
- [ ] Retest med full Windows-pakke, større blandet utvalg, nettverksdisk,
  avbrudd, gjenåpning på annen klient og endret plass/policy.
- [x] Selektiv revurdering av utelatelser med lagret hash på uendret
  revisjon, dekning og søk i a20. Praktisk akseptanse åpen.
  Videre ytelsesmålinger følger a27.

## Operasjonslogging, recovery og robust filutvalg – a15–a18

Status a18 (2026-12-12): felles lesemodell og eksport, UID-bundet lokal
diagnostikk og Work-historikk, tidligere ordinært PUID-retry og separat
jobbliste-recovery er implementert med avgrenset regresjon. Se
[loggkontrakten](../LOGGING-PROVENANCE.md). Ikke ferdigmarkert før Windows-
og nettverksakseptanse. Full operasjonsdekning, Setup for logging,
retensjon/kuratering, supplert historisk retry, distribuert konfliktlås
og separat run-outputpolicy per operasjonskontrakt gjenstår. Se oppfølgingen for a19 ovenfor.

- [x] Filvis PUID-kopilogging, fortsatt behandling ved filfeil, ett nytt
  forsøk, sluttstatus og separat feilliste. Verifiserte kopier alene
  inngår i Work-historikk; Source og maskinevidens uendret.
- [ ] Praktisk akseptanse med låst, manglende og tidsstempelendret fil
  på Windows/nettverksdisk; test også delvis fullført, null kopierte,
  loggåpning, avbrudd, gjenåpning av historie og stort filutvalg.
- [ ] Felles operasjonslogg for alle app-operasjoner, kontekstuell
  tilgang/eksport fra relevante vinduer og samlet kjørelogg. Avklar
  identitet, loggformat, plassering, rotasjon, tilgang og personvern,
  inkludert tidlige feil før sikkert output er identifisert.
- [x] a18: eksplisitt senere omkjøring av gjenværende feil fra tidligere ordinær
  PUID/UNKNOWN-eksport med samme integritetskontroll.
- [ ] Retest historisk retry på Windows; supplerte formater krever historisk
  klassifiseringsbinding.

## Operativ portabilitet – a14

- [ ] Praktisk akseptanse: samme deling/disk på to Windows-klienter med
  ulik bokstav; klientlokal alias til tidligere bokstav, åpne eksisterende
  liste, verifiser rapporter, PUID, A270/A280 og faglig validering uten
  automatisk rekjøring. Test også avvisning av opptatt bokstav.
- [ ] Hent flere ferdige Work-jobber individuelt i ny liste; kontroller
  UID, kontrollpunkt, alias ved kollisjon, duplikatavvisning, historikk,
  lagring, gjenåpning og fortsatt faglig validering. Funksjonen bygger på
  eksisterende Work-først-API.
- [ ] Generell flytting med endret relativ struktur eller opptatt tidligere
  bokstav er separat framtidig migrering; ingen automatisk omskriving av
  kilde-/evidensstier.

## Prioritert videreføring fra v0.2.7-a44 (2026-12-04)

Den samlede arbeidsanalysen med konkret kart over nye og klassiske flater,
Noark-nivå 1–9, U1/U2, metadata og faglige gjennomganger, DAKM, Work-registre,
rapporter og bevaring ligger i
[Noark 5 – faglig kontroll og rapportering](../quality/NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md).
Bruk dette som faglig hovedgrunnlag for de neste inkrementene; den øvrige
backlogen beholdes som overordnet og historisk funksjonsoversikt.

- [x] a45: fire felles hovedinnganger, statusavhengig startvisning og første detaljnavigasjon fra jobb, deljobb og historikk. Praktisk test avsluttet 2026-12-04; resterende navne-, detalj- og paritetspunkter følges i GUI-ToDo og NAV-kartet. Ingen påstand om full NAV-paritet eller alle jobbtilstander.
- [x] a46: Individuelle analyser og U1/U2-dekning på nivå 1–9. Praktisk prøve på autorisert lokal arbeidsjobb dokumentert; commit `b0de246469c1b10f3764d8bb92d7eaa631ac0b52` og full Windows-test etter fix1 (5439 kjørt, 5396 bestått, 43 hoppet over, ingen feil) verifisert i pushet testlogg. Full uttrykksparitet, store enkeltresultatfiler og øvrig praktisk dekning gjenstår. Se [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).
- [x] a47: implementert generiske metadata-/verdifordelinger for åtte XML-nivåer, hele uttrekket og entydig arkivdel, inkludert understrukturer, relasjoner og attributter. Nivå 9 beholdes i eksisterende PUID-/dokumentflate. Supplerende SHA-bundet SQLite-leseindeks, ikke ny valideringsmotor. Norske etiketter og valgfri panelorientering i de to analyseflatene. Bestått test.bat før fix1 og avsluttet praktisk test etter fix1 på flere arbeidsjobber rapportert 2026-12-04. Commit `5692fae13caabf0313c8896d91b83ac61a4c0035` og pushet fulltest etter fix1 verifisert: 5464 kjørt, 5420 bestått, 44 hoppet over, ingen feil. Storfiltest, øvrige nivåer og full forekomstnavigasjon gjenstår. Se [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).
- [ ] a48: første felles detaljviser, sidevis originaltekst og struktur, eksplisitt ekstern editor-kopi, forekomstnavigasjon, sammendrag før resultatvalg, kompakte Analyse-innganger og Setup-standardorientering implementert. Praktisk akseptanse gjenstår. Pushet fulltest er nå verifisert (5484/5438/46 uten feil); dette er ikke bevis på komplett praktisk GUI-paritet. Se [Felles detaljviser](../gui/XML-JSON-OG-FOREKOMSTINNSYN.md) for konkrete ruter og begrensninger. Full logg-/NAV-paritet, dokumentåpning og storfiltest gjenstår. Pushet a48 verifisert ved commit `234f8937921b5a93e1973abcb620867e35a71e55`; praktisk fullverifikasjon er ikke dokumentert.
- [ ] a49: M-ID-kolonne og søk i Metadata og verdier, eksakt versjons-/namespace-/objekt-/feltstikobling til XSD, katalogvisning med standardverdier, avleveringsbetingelser og eksisterende kravregister. Første generell metadatareferansemodell. Kildene er verifisert mot de seks XSD-filene i kildecommit `8d28e312e1e38af8cb93bfe05cecef11e09af34f`. 158/158/159 M-merkede typer og 315/315/336 feltstier for 3.1/4.0/5.0. Praktisk test gjenstår; pushet fulltest er verifisert (5496/5450/46 uten feil). Full normativ katalog- og kravrevisjon, øvrige standarder og bekreftede krav-kontrollkoblinger gjenstår. Se [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).
- [ ] a50: første faglige registreringer på observerte verdigrupper, eiere uten felt og enkeltobjekter i Metadata og verdier. Direkte/relaterte bobler og kildebundet historikk, eksisterende DAKM-oppslag, eksplisitt lagring i `depot_annotations.json`. KS-fremdrift og aktiv arbeidsfase; DAKM for funn med dokumentert M-ID og versjon. Ingen automatisk statusarv. Pushet a49 verifisert ved commit `9c2a131eb747efc864a1fefafd57aec6895f8e57` og fulltest 5496/5450/46 uten feil. A50 pushet fulltest 5513/5467/46 uten feil er verifisert; praktisk test gjenstår. Felles visning av A4/A31/A37/A50-registreringer, utvalgte delmengder av verdigrupper, komplett nivå 1–9-paritet og filtrering med/uten registrering gjenstår a51/a54.
- [ ] a51: A50s strukturerte `assessment`-grunnlag projiseres i eksisterende A32/A33-rapportkjede via idempotent adapter i Qt. Eksakt lagret metadataindeks, rapport, jobb og manifest kontrolleres; sperret historikk beholdes, medlemstall og unike eiere holdes adskilt. Egne samlings-/objektregistreringer og siste direkte vurdering kontra historikk, separat fra KS-funn og depotvedtak. Mottakervalg og forhåndsvisning tydeliggjort; to lokale delingsoversikter med SHA-256 inngår i eksisterende atomiske rapportpakke. Ingen automatisk utlevering eller AIP-finalisering. Pushet a50 verifisert ved `5a64ee9e21811f2348b31be04b6ed879b9791d14` og fulltest 5513/5467/46 uten feil. A51 isolert test 106/100/6 uten feil. Praktisk Windows-fulltest fant stialiasfeil ved A32-integrasjon (kort 8.3-sti mot langt Work-navn), rettet i a51-fix1 med normalisering og Work-tilhørighetskontroll. Pushet a51-test etter fix1 er verifisert: 5528/5482/46 uten feil. Store rapporter, mottakerinnhold og praktisk akseptanse gjenstår. Headless A32/A33 krever eksplisitt aktivering av adapteren; eldre eksportveier og full tverrvisningsparitet gjenstår.
- [ ] a52: første portabel og skrivebeskyttet innsynspilot over eksisterende komplett A37-objektindeks. Pushet a51 verifisert ved `c5e1e757c5b1c422fbddbcdf86918ff8d451e747`, fulltest 5528/5482/46 uten feil. Ny lesekontekst i `app/portable_insight_v027_a52.py` binder eksplisitt Work, jobb-UID, original depotrapport, rapportmanifest og valgt A37-manifest/SQLite med SHA-256. Flyttede kopier godtas på byteidentitet ved åpning, uten å endre operativ indekskontroll eller historiske absolutte stier. Globalt/feltspesifikt/eksakt søk, arkivdel, direkte barn og underhierarki, helutvalgssortering, sidevisning og tilbakeflyt. Felles «Innsyn…» i navigasjonsraden og inngang fra Arkivstruktur. Eksplisitt Source-XML-kopi, ingen fallback; dokumentåpning krever entydig DOKUMENT/DOKUMENTER-referanse, rapportbundet XML, støttet dokumenttype og indeksert SHA-256/SHA-512. Verifisert lokal midlertidig kopi (maks 1 GiB), PDF/bilde/tekst, ingen originalfilåpning eller kjøring fra arkivkopien. Original depotrapport og direkte A5/A37-merknader leses; A50/samlingshistorikk og komplett relasjonssøk gjenstår. Ingen ny jobb, automatisk validering, indeksbygging i bevart Work, distribusjonsfilter eller komplett pakkemanifest. Kildegrunnlag for dokumentobjektfeltene kontrollert i Noark 5 3.1/4.0/5.0 `arkivstruktur.xsd` ved `8d28e312e1e38af8cb93bfe05cecef11e09af34f`; ingen nye normative regler. Praktisk flyttet/offline kopi, native Qt, store uttrekk, A37-integrasjon, sikkerhetsgjennomgang, komplett bevarings-/distribusjonskontrakt gjenstår. Se [Portabelt innsyn](../architecture/PORTABELT-INNSYN-OG-BEVARING.md).
  - a52-fix1: ordinært Innsyn fra gjeldende jobb (aktivt uttrekk foreslås), separat åpning av eksisterende arbeidsjobb fra Work uten innlasting av jobbliste, og uendret portabel leser for bevart kopi. Bruker velger eksplisitt klargjøring ved manglende objektindeks. Registrert Source og Analyse sin gjeldende depotrapport brukes bare i ordinær arbeidsjobb; historiske kopier velges separat. Ingen automatisk ny kontroll. Valgfritt metadataetterarbeid for ett/flere uttrekk i eksisterende «Legg til / kjør deljobb på nytt»-dialog, Kjør-meny og Innsyn-velger; foreløpig egen eksplisitt handling, ikke ny nummerert deljobb, automatisk kjøreprofil eller endring av lagret hovedjobb/etterkontrollstatus.
  - Gjenbruk A37 for objekthierarki. Separat SQLite-projeksjon i `noark5_evidence/insight_metadata_v027_a52/` for skalarverdier og attributter (også gjentatte/nøstede felt) fra `arkivstruktur.xml`, `loependeJournal.xml`, `offentligJournal.xml`, `endringslogg.xml`. Rotelementer kontrollert mot Noark 5 3.1/4.0/5.0 XSD ved `8d28e312e1e38af8cb93bfe05cecef11e09af34f`. Ingen nye normative regler. Felles feltstitabell begrenser duplisering; sidevis Unicode-tekstsøk med eksakt verdi eller delstreng, felt-/filfilter og XML-linje. Delstrengsøk skanner avgrenset SQLite-utvalg, ikke fulltekst-FTS. Blandede tekstelementer, haletekst, kommentarer og andre XML-filer er ikke fullstendig indeksert. Manifestet binder jobb-UID, rapport, arkivstrukturhash, XML-filhash og database; manglende valgfri XML vises eksplisitt. Journal/endringslogg er observert ved klargjøring, ikke automatisk attestert av tidligere kontroll. Gjenbruk ved samme filbytes, ny revisjon ved endret fil; ingen overskriving av tidligere indeks. Bare fullført rot-XML-indeks publiseres. Allerede fullført A37-indeks kan beholdes dersom separat rot-XML-bygg feiler/avbrytes. Kopier med eksisterende indeks kan søkes uten Source; XML-åpning verifiserer forventet SHA-256, ingen skrivehandling i portabel sesjon.
  - Mål indekserte felt, XML-bytes, SQLite-bytes og tidsbruk per klargjøring (A37 og rot-XML separat). Syntetisk lokal Linux-test: 125 001 metadatafelt, 5 599 660 XML-bytes, 11 452 416 SQLite-bytes, 0,823 s inkludert bygg/verifisering; delstrengssøk 0,039 s (25 000 treff). Bare rot-XML-måling, ikke A37-bygg, produksjonsuttrekk eller nettverksdisk. Retest representative små og større uttrekk; ikke bruk syntetisk resultat som kapasitetsgaranti. Dokumentinnhold leses ikke. Egen valgfri dokumentfulltekstjobb krever avtalt formatdekning, ekstraksjon/OCR, sikkerhets-/tilgangsgrenser, avbrudd/gjenopptakelse, kildeidentitet, måling av dokumentvolum/tid/disk og separat rapport om utelatte/feilede filer. Dokumentfulltekstsøk er senere innført som ordinær Work-pilot i a53. Komplett relasjons-/XPath-kontekst, OCR, portabel fulltekst og automatisk planlagt etterarbeid er fortsatt åpne.
- [ ] a53: valgfri dokumentfulltekst i ordinær Work, egen individuell etterarbeidsoppgave med Start/Fortsett, avbrudd og atomisk kontrollpunkt per fysisk dokument. SQLite FTS5, lokal tekstekstraksjon av PDF-tekstlag, DOCX og tekstfiler; separat dekning/utelatelser, faktisk tidsbruk og diskplass, søk også i delvis indeks. Gjenbruk eksisterende A37/XML-/rapportbinding, ingen ny kontroll eller endring av kilde/hovedjobb. Avgrensede størrelses-, tids- og minnegrenser, ingen OCR; portabel fulltekst og mottakerfiltrering gjenstår. Ordinær kjøreprofil: foreslå A270 metadata og A280 dokumentfulltekst etter A260/før A900, begge opt-in; faktisk register-/runner-integrasjon gjenstår. Se [Dokumentfulltekst og indeksering](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md). Pushet a52 verifisert ved `cef2366b3d4c0ea098f0f1a5e9c67278bcfbbd10`, fulltest 5567/5519/48 uten feil. Pushet baseline manglet fix2-filer (Enter i søk); de er inkludert i a53. Praktisk a52: metadataindekser klargjort for flere uttrekk, med gjenbruk av A37 der grunnlaget var gyldig, målt tid/plass og åpning av ordinært Innsyn. Ny metadataetterarbeids-splitter lagrer forhold. Praktisk a53: løpende status, avbrudd, søk i stoppet/delvis indeks, fortsettelse fra lagret fremdrift og fullført behandling observert. Fullført betyr ikke at alle filer inneholder søkbar tekst. Pushet a53 `a8c85ab59a5475eeeff65983b12bd2be0a083691`; fulltest 5585 kjørt, 5535 bestått, 50 hoppet over, 0 feil verifisert i `docs/test-results/v0.2.7-a53.md`. Full applikasjonsomstart før fortsettelse, direkte dokumentåpning, sluttindekssøk, flerjobbstatus og større dokumentmengder gjenstår som praktisk akseptanse.
- [ ] a54: prioritert GUI-konsolidering og ordinær kjøreprofilintegrasjon. Først ett samlet Innsyn-søk med valgbare kilder (metadata, journaler, endringslogg, dokumentinnhold), tydelig dekning og avgrensning, treff med arkivkontekst og direkte dokumentinnsyn; separat indeksklargjøring og status i etterarbeid/Kjøredetaljer. Forhåndsberegning av tid/plass og gjenstående arbeid, opt-in A270/A280 i eksisterende arbeidsflyt uten å endre historiske jobber. Deretter gjennomgå alle 54 NAV-punkter og GUI-ToDo, de fire permanente kontrollarbeidsflatene, visningsvalg, geometri, navigasjon og ergonomi. Ikke lukk punkter uten verifisering. Del opp arbeidet i flere inkrementer dersom integrasjon/regresjon krever det; ikke gjør a54 til en utestet stor ombygging.
- [ ] a55: indeksintegrasjon, separat status og kjørehistorikk. Pushet `dda672ddd225a48b87ec02c5b3c73f279bec7508`; fulltest 5617/5567/50 uten feil. Praktisk indeks-, runner- og GUI-akseptanse gjenstår. Ikke release-kandidat.
- [ ] a56: gjennomgang per NAV-01–54 og GUI-001–034, konkrete rettelser i Depotvurdering og indeksvisning. Se [NAV](../gui/DETALJNAVIGASJON-OG-INNSYN.md) og [GUI-ToDo](GUI-TODO.md). Praktisk retest gjenstår.
- [ ] a57: konsolider aktive GUI-ruter, knapper, splitter og separat modusgeometri. Prioriter åpne høye NAV-/GUI-krav, identitetsbinding og lesbarhet. Ikke fjern eldre funksjonalitet.
- [ ] a58: felles kjøreplanlegging, tidlig Source-inventering, samlet kapasitetsanslag og deljobb-/profilvalg for merkede nye jobber i begge modi. Praktisk akseptanse før RC.
- [ ] Etter a58, før RC: Setup-policy for tidlig ressursundersøkelse med sikker gjenbruk/ugyldiggjøring (GUI-035), og felles informativ startdialog med eksplisitt valg med/uten indeksering (GUI-036), samt responsiv fasevis undersøkelse med delvis avbrudd og ordinær start uten utelatte indekser (GUI-037). Se indeksarkitektur for kontrakt og akseptanse; ingen ny automatisk indeksering.
- [ ] Etter a61: ergonomisk kompaktering av Avansert modus på én skjerm (GUI-038–040); prioriter aktiv jobb, merkingsrad og fleksibel plassdeling med bevaring av eksisterende funksjoner. Ikke utsett ordinær praktisk flerjobbregresjon for kosmetikk.
- [ ] RC: helhetlig regresjon og praktisk akseptanse, større uttrekk, flerjobb, avbrudd/fortsettelse, historikk, flyttbare kopier og rapportering. Flytt milepæl dersom kravene ikke er oppfylt.
- [ ] v0.2.7: endelig QA, versjonsklargjøring og releasenotater.

### Prioritert leveranseplan etter pushet a53

A54 er neste planlagte funksjonelle milepæl. Del opp i flere inkrementer ved
behov; milepælen er ikke en garanti om at alle punktene kan ferdigstilles i
én delta. A55 er gjennomført som indeksintegrasjon; a56/a57 og
release-kandidaten følger før eventuell release. Gjennomføring og teststatus registreres per konkret krav.

| Prioritet | Arbeid | Referanse / akseptanse |
| --- | --- | --- |
| H | Felles Innsyn-søk med kildeavkryssing og synlig indeksstatus | GUI-030/033, NAV-19–24: metadata alene, hver journal/endringslogg, dokumenter alene og kombinasjoner; enheter og avgrensning tydelig |
| H | Treffkontekst og direkte dokumentåpning | Eksakt eier, arkivdel, saksnummer, journalpost, dokumenttittel, filreferanse og utdrag der kjent; tilbakeflyt og sikker dokumentkopi |
| H | Forhåndskontroll og ressursestimat | GUI-031: XML-/dokumentinventar, ledig Work-/tempplass, forventet sluttindeks og toppforbruk, usikkerhet og gjenstående tid |
| H | A270 og A280 som selvstendige valgfrie deljobber | GUI-032, foreslåtte ID-er: verifiser ledige ID-er, API, register, reelle avhengigheter og normal runner-/logg-/PREMIS-kontrakt før implementasjon |
| H | Flerjobb og fortsettelse | GUI-029/032: valgfritt per jobb, individuell status, sikker stopp/fortsett, omstart; ingen ny A100–A260 bare for indeks |
| H | Samlet status i Enkel/Avansert og Kjøredetaljer | Skille teknisk kontrollutfall fra indeksfremdrift og dekning; direkte innsyn i indeksstatus og separat start/fortsett |
| H | NAV-01–54 og GUI-ToDo | Kartlegg aktiv klasse/signal, registrer implementert/delvis/åpent og verifiser begge modi; ikke fjern funksjoner for å redusere antall knapper |
| M | Ressursgrenser i Setup | Konfigurerbare validerte grenser for filstørrelse, sideantall, tekstmengde, tids-/minnebruk og kapasitet; policyendring skal ha dokumentert indeksidentitet, ikke stille gjenbruk |

Release-port (etter a56/a57): full Windows-regresjon, representativt større syntetisk
materiale og autoriserte lokale uttrekk, eldre Work og jobblister, avbrudd/
omstart/fortsettelse, flerjobb, rapportrevisjoner, portabel/offline åpning,
bevaringsgrunnlag, installasjon, dokumentasjonskontroll og release-gate.
Release først når obligatorisk omfang er testet, og resterende begrensninger
er eksplisitt avgrenset i releasenotatene.

Etter v0.2.7, med egen prioritering: OCR, flere dokumentformater og målt
parallellisering; søk på tvers av uttrekk; mottakertilpassede og verifiserte
innsynspakker; videre DAKM, Noark-kravdekning, Noark 4 og SIARD; Ingest,
depotbehandling og eksisterende DIAS-bevaring. Ingen ny pakkemotor eller
automatisk utlevering. Dette er veikart, ikke ferdige funksjoner.

Versjonsfordelingen er et forslag, ikke ferdig implementasjon. **Beslutning
2026-12-04:** Analyse og klassiske Qt-Resultatvisninger beholdes som varige,
komplementære perspektiver, også etter oppnådd funksjonell paritet. Felles
resultat-, DAKM-, vurderings- og rapportgrunnlag skal konsolideres, ikke
nødvendigvis GUI. Bevar klassiske spesialfunksjoner. Se punkt 2.4 og 2.5 i
det faglige hoveddokumentet for beslutning og navneforslag. Punkt 6.4–6.5
presiserer eksisterende statusfamilier, faglig terminologi og felles
bobleindikator med kildebundet historikk. Ingen automatisk statusarv eller
ny parallell vurderingsdatabase. Sporadiske
a34-testfeil må årsaksavklares, ikke
maskeres av ny testkjøring. Små og store kosmetiske GUI-punkter registreres
fortløpende i [GUI-ToDo](GUI-TODO.md) uten å duplisere den faglige planen.

## Praktisk testoppfølging fra a45 (2026-12-04)

Testgrunnlag: autoriserte lokale arbeidsjobber med eksisterende Work. Reelle uttrekksdetaljer beholdes utenfor repoet; bruk syntetiske fixtures for reproduserbare regresjoner.
Praktisk a45-test avsluttet. Ingen ny hovedkjøring inngår i oppfølgingen.
Fire arbeidsflater, dobbeltklikk på jobb og deljobb samt loggåpning er
prøvd; full automatisert teststatus og kildekode etter lokal a45-innlegging
er ikke verifisert her. GUI-funn og avgrensede navigasjonsforbedringer
registreres i [GUI-ToDo](GUI-TODO.md).

- [ ] **Kilde- og omfangsavstemming (a46/a47):** Analyse viser formatgrupper med teksten «Hele uttrekksmappen (ikke avgrenset)». Historisk Arkade/PRONOM kan vise et annet filantall enn det avgrensede fysiske dokumentinventaret; en slik forskjell er observert i praktisk bruk. Undersøk hvilket datasett hver flate faktisk bruker, omfang, tidspunkt og hvilken evidens som er gjeldende; ikke erstatt eller summer historiske kilder ukritisk. Skille importert KDRS Query Standard/U1/U2 fra DWM sine egne XPath-kontroller; manglende ekstern import er ikke manglende intern kontroll.
- [ ] **Depotvurdering og status (a50/a51):** arkivdeler kan ha ukjent teknisk status samtidig som filteret «Manglende eller usikkert grunnlag» ikke gir treff, og tidligere valgte arkivdels detaljer blir stående. Undersøk statusgrunnlag og filtersemantikk separat; ikke konstruer arkivdelstatus fra uttrekkets samlede resultat. Tøm/marker foreldet detalj og sperr handling uten gyldig valg (GUI-019). Avstem også teknisk fullført arbeidsflyt mot faktisk kontrollutfall og faglig status; fullført er ikke bestått eller godkjent.
- [ ] **Evidens og rapporthistorikk (a48/a51):** skill gjeldende og historiske depotrapporter, HTML/JSON, kilde, kjøring, filrolle og integritet. Behold alle rapporter. Fra Arkade-dekning skal dokumentert mapping kunne åpne relevant DWM-test uten å likestille testene. Intern skrivebeskyttet detaljviser som standard; ekstern editor konfigurerbar i Setup, med alternativ åpning eksternt. Historiske resultatfiler må verifiseres mot valgt kjøring; felles overskrevet fil er ikke automatisk historisk evidens.
- [ ] **KS som sammenhengende faglig arbeidsprosess (a50/a51):** gi brukeren synlig arbeidsfase, vurdert/ikke vurdert/krever avklaring, gjenstående arbeid og neste naturlige handling, uten tvungen lineær rekkefølge. Koble Veiledet KS, Funn og vurderinger, Alle tester, Arkivdeler, Kilder og evidens og Rapportutkast gjennom samme jobb-/kilde-/vurderingsgrunnlag. DAKM-standardtekster tilgjengelige ved vurdering med proveniens. Behold manuell eksplisitt lagring og skille mellom funn, vurdering, innstilling og endelig depotgodkjenning.
- [ ] **Forståelig rapportløp (a51):** foreslå tydelige steg: velg mottaker, velg innhold, faglig innstilling, forhåndsvis, generer. Forklar hva som inkluderes i lesbar rapport versus komplett evidenspakke. Vis ikke tom forhåndsvisning uten forklaring. Ingen automatisk innstilling, godkjenning, eksport eller utsendelse.
- [ ] **Testinstruks per increment:** kort separat .md utenfor hoveddeltaet, nøyaktig modus (Enkel/Avansert), aktiv jobb, meny/fane/knapp, handling og forventet resultat. Prioriter få representative brukerhandlinger med forventede resultater, ikke omfattende manuell sammenligning av tekniske JSON-filer. Ved fix leveres kun inkrementell ZIP med nødvendige rettelser; kjør ordinær test.bat og fortsett opprinnelig praktisk testliste, uten egen fix-testinstruks. Skill automatiserte og praktiske tester samt gjenbruk av Work fra nødvendige nye kjøringer.

## Praktisk testoppfølging fra a46 (2026-12-04)

- [ ] **Analyse og lesbarhet (a47/a48):** a46 viser lagrede individuelle analyser, U1/U2-dekningskart og avstemming. Faglig gjennomgang må starte med forståelige norske målefeltnavn, resultat og kontekst, med teknisk evidens i et eget detaljnivå. Begrensningsstatus må fortsatt fremgå. Se GUI-023 og [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).
- [ ] **Dekning og omfang (a47/a49):** praktisk gjennomgang viser både tilgjengelige og utilgjengelige målefelt og kartlagte U1/U2-punkter på uttrekksnivå. Dette er ikke full uttrykksparitet. Undersøk utilgjengelige målefelt før eventuell ny kjøring; C19 mangler egen arkivdelmåling og avstemming i A130. A47 viser separat observerte direkte dokumentbeskrivelsesrelasjoner per eier og arkivdel, ikke en rekonstruksjon av lagret C19. Dokumentinventaret er synlig i a46, men tidligere brede PRONOM-rapporters omfang skal fortsatt avklares per kilde og visning.
- [ ] **Fleksibel GUI (a48/a54):** separat vindusgeometri for Enkel og Avansert modus, med skjerm-/DPI-tilpasning (GUI-017). Felles valg mellom topp/bunn og venstre/høyre for resultattabell og verdier/detaljer, med lagring og drabar splitter (GUI-022). A47 innfører valg og lagret splitterforhold i Individuelle analyser og Metadata og verdier. Viderefør felles mekanisme i detaljviseren a48 og konsolider øvrige flater a54. Ingen påvirkning av analysegrunnlaget.

## Praktisk testoppfølging fra a47 (2026-12-04)

`test.bat` rapportert bestått for a47 før fix1. Første åpning av
Metadata og verdier for valgt arbeidsjobb forsvant etter indeksering. Fix1 endret
Qt-tabellsortering til native sammenligning med typede verdier, og sikret
venting på avsluttet bakgrunnstråd før neste spørring; også egen Qt-regresjon.
Metadataarbeidsflaten er deretter praktisk prøvd; testgjennomgangen er avsluttet. Den eksakte opprinnelige krasjårsaken er ikke bekreftet.
Se faglig dokument for generelle testavgrensninger og syntetiske eksempler.

- [ ] **Prioriter Analyse-samordning (a48 og videre):** gruppér beslektede innganger etter brukeroppgave, ikke stadig flere fullbreddeknapper nederst. Forslag og krav i GUI-025. Bevar fire hovedinnganger og eksisterende funksjoner/registre. Første samordning prioriteres nå sammen med felles detaljviser; større GUI-ombygging avklares før implementasjon. Full konsolidering a54.
- [ ] **Metadatareferanser (a49):** gjenbruk versjonert katalog for M-ID, navn, eierobjekt/feltsti, kildereferanse og relevans. Ikke koble kun etter lokalt feltnavn; skill entydig, flertydig, ikke kartlagt og ikke relevant. Vis M-ID først i Metadata og verdier. Referansekontrakten skal kunne utvides til Noark 4s dokumenterte metadatareferanser, tabell og felt, SIARD-skjema/tabell/kolonne og andre datasett med egne katalogidentiteter. Ingen påstand om at disse adapterne eller normativ kravdekning er implementert. Se GUI-026.
- [ ] **Lesbarhet og sidevisning (a48/a54):** behold valgt egenskap ved omfangsbytte, ellers automatisk første synlige rad. Vis Forrige/Neste bare ved flere sider; bevar korrekt valgt rad, filter, antall og omfang. Kolonnesortering er foreløpig begrenset til synlig side. Se GUI-024.
- [ ] **Visningsvalg (a54):** felles Setup-standard for detaljer under, til høyre eller siste brukte (default); fortsatt lokalt orienteringsvalg og separat splitterforhold. a47s panelbytte fungerer i praktisk test. Separat hovedvindugeometri for Enkel/Avansert og Qt-advarsel på to skjermer er fortsatt åpent (GUI-017/022).
- [ ] **Regresjon og kildegrunnlag:** retest a47 ved første indeksering, gjenbruk av cache, avbrudd/lukking, sidevisning og konkrete forekomster på flere nivåer og store uttrekk. Gjenbruk eksisterende Work; ikke kjør A130/A140 eller hovedarbeidsflyten på nytt kun for GUI-test. Hold teknisk utførelse, observerte XML-verdier, standardverdikontroll og faglig vurdering adskilt.

## Praktisk testoppfølging fra a52–a53 (2026-12-04–05)

Praktisk bruk av autoriserte lokale arbeidsjobber gir funksjonelle
observasjoner, ikke en ny normativ kontroll eller full release-aksept.
Se [Dokumentfulltekst og indeksering](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md)
for syntetiske eksempler, avgrensninger og krav til ressursestimat. Behold
Source, Work, kontrollhistorikk og allerede ferdige indekser. Faktiske
uttrekkstall og skjermbilder oppbevares utenfor repoet.

- [ ] **Én samlet innsynsarbeidsflate (GUI-030):** Bruker skal ikke måtte lete i
  Dokumentindeksering for å søke i dokumenter. Samme søkefelt, Enter/Søk, tydelige
  avkryssingsvalg for arkivstruktur/metadata, løpende journal, offentlig journal,
  endringslogg og dokumentinnhold; flere kilder samtidig. Vis indeksstatus,
  dekning, manglende kilder og avgrenset/delvis indeks før søk. Skill treff-enheter
  (objekt, metadataforekomst, dokument), ikke summer eller dobbelttell som
  unike dokumenter. Behold eksisterende kildebundne lese-API-er. Vis arkivdel,
  saksnummer/mappeID, journalpost/registreringsID, dokumenttittel og utdrag når
  entydig koblet. Ukjente og flere mulige referanser skal være synlige som slike.
  NAV-19–24: eksplisitt dokumentåpning, objekt-/XML-kontekst og tilbake til samme
  treff, side, filter og omfang; aldri skrive eller kjøre ny kontroll ved åpning.
- [ ] **Forhåndskontroll og ressursbehov (GUI-031):** før start/fortsettelse,
  vis per jobb hvilke XML-filer og dokumentinventar som faktisk inngår, antall,
  størrelser, typefordeling, eksisterende indeksplass og hva som gjenbrukes.
  Bruk verifisert dokumentinventar fra A140 der dette er tilgjengelig og korrekt
  avgrenset; ellers sikker inventering av valgt DOKUMENT/DOKUMENTER med undermapper,
  uten dokumenttekstlesing. Mål ledig plass på Work og lokal midlertidig disk;
  skill sluttindeks fra ekstra topp-/journal-/midlertidig plassbehov. Beregn
  usikre intervaller basert på relevante faktiske kjøringer, per indeks og
  resterende oppføringer, ikke en garanti fra filantall alene. Vis ukjent når
  grunnlag mangler. Logg målingene og beregn estimert gjenstående tid fortløpende.
  Bruk relevante lokale målinger for beregning i appen; aldri publiser reelle
  uttrekksmålinger i repoet. Måling for én maskin eller teksttype er ikke et
  bevis for andre miljøer, OCR eller alle formater.
- [ ] **Valgfri indeksering i arbeidsflyten (GUI-032):** registrer A270 metadata
  etter riktig A250/A260-grunnlag og A280 dokumentfulltekst som separate,
  individuelle opt-in-valg per jobb/kjøreprofil før eventuell A900. Begge skal
  også kunne velges som etterarbeid for en allerede kontrollert jobb, uten ny
  hovedkjøring. A280 krever kilde-/rapportbundet objektgrunnlag, ikke nødvendigvis
  hele A270-rot-XML-indeksen; kontroller avhengigheter og reell kjøreplan i API.
  Avbrudd, egen ventende/stoppet/ferdig-status, kontrollpunkt, gjenopptakelse,
  logging og PREMIS etter etablerte kontrakter. Ingen endring av historisk
  kontrollprosent, ingen omkjøring av A100–A260 for å fortsette en indeks,
  ingen automatisk utlevering eller inkludering av sensitiv tekst i AIP.
- [ ] **Praktisk innsyn og ergonomi (GUI-010/022/028–033):** a52-fix1s resultatfelt
  hadde for lite plass; a53 har implementert splitter i metadataetterarbeidet,
  men praktisk retest og lagret forhold gjenstår. a53 fulltekst-dialog har synlig
  horisontal splitter. Flytt lange tekniske rapport-/indeks-/SHA-stier til Kilde
  og integritet; vis arkivnavn og søkedekning først. Norske Ja/Nei i bekreftelser.
  Forklar deaktivert søk når indeks mangler, er opptatt, tom eller i gjenoppretting;
  ingen feilaktig Source-dialog ved Enter. Fortsett-bekreftelse viser restarbeid,
  estimat og ledig plass, ikke samme generelle oppstartstekst. Etter indeksendring
  må tidligere treff merkes utdaterte/ryddes og nytt søk være tydelig tilgjengelig.
  Praktisk bruk viser bevart søkeord, men tom treffliste etter
  fullføring; det er ikke dokumentert at nytt søk er forsøkt eller feiler.
- [ ] **Resterende praktisk akseptanse:** a53-fulltest er bestått; retest Enter i objekt-/XML-/
  dokumentsøk, omstart av DWM før fortsettelse (ikke bare stopp/fortsett i
  samme økt), Les indeksert tekst og Dokumentstatus, direkte dokumentåpning,
  søk etter fullføring, større dokumentindekser, feil/timeout/retry,
  avbrudd i nettverks-I/O, lagringsgrenser, flyttet/frakoblet kopi og alle
  relevante INNSYN-T01–T17/NAV-punkter. Ingen ny teknisk kontroll bare for retest.

## Faglig kontroll, kilder og presentasjon

- [ ] Systematisk krav-/kontrollplan og dekningsmatrise for komplett uttrekk; skille ikke kjørt, ikke relevant, avbrutt, feilet og bestått; sikre riktige hovedtall og separat faglig godkjenning.
- [ ] Koble hver kontroll, advarsel, merknad og frivillig stikkprøve til faktisk XML-evidens: kildefil, XPath, linje, system-ID, parent/child/søsken, og dokumentfil hvis referansen finnes.
- [ ] Forbedre XML-evidens: justerbare vertikale/horisontale paneler, hele seksjonen i XML, trestruktur arkiv→arkivdel→klassifikasjonssystem→klasse→mappe→registrering→dokumentbeskrivelse→dokumentobjekt, «3 av 10» der eksakte søskentall er kjent, sorterbare kolonner, lange stier og tekstbryting. Avgrens lesingen for store XML-filer.
- [ ] Standardverdikontroller: egen smal M-ID-kolonne (M300/M082/M500/M502), synlig aktuell Noark-versjon fra XSD, bakoverrettet sammenligning 5.0→4.0→3.1, ingen falsk tredobbelttelling, relevante spesifikasjons-/XSD-referanser. Norsk språk i stedet for interne statustekster. Vis faktiske observerte og forventede verdier side om side.
- [ ] Identifiser XSD-revisjoner etter `xs:schema`, endringshistorikk, schema-struktur og SHA-256; bevar ukjente varianter som evidens med UUID/hash/proveniens; sammenlign ADDML uten blindt å stole på den. Delbare regeldata uten depotmateriale.
- [ ] Resultatvisninger: kort, evidensbasert oppsummering på Oversikt; lesbare navigasjonslenker til avvik; filtrering etter status, kilde, arkivdel, type, metadata-ID og uavklarte vurderinger; kolonneklikk for numerisk og alfabetisk sortering; mer plass til hovedinnhold enn knapper; bevar valgt splitterstørrelse.
- [ ] Årsfordeling: 0 bare når den relevante tellingen faktisk er gjennomført; ukjent er ikke 0; totalsummer skal markere ufullstendig grunnlag, med diagram/tall/begge og drabar skillelinje.
- [ ] Samle alle testresultater (DWM, Arkade, Siegfried, KDRS Query, manuell vurdering) uten å miste kilde-/kjøringsidentitet, inkludert gjenbrukbar kanonisk modell, rapportadaptere, uttrekkssammenligning og statistikk.

## Rapport, prosess og bevaring

**Avklart a16:** Produksjonslinjen er mottak → validering → kvalitetssikring/arkiveiers innholdskontroll → dokumentert aksept, retur eller avvisning → bevaring med eksisterende DIAS-pakkemodul → forvaltning. Beslutningsrapporten skal inngå i det relevante bevaringsgrunnlaget. Det etableres ingen ny AIP-pakkemotor. Original SIP bevares eller utelates etter depotets eksplisitte valg, ikke modellens egen anbefaling. Journalføring hos arkiveier og depot er to parters dokumentasjon av samme utveksling. OAIS/KDRS/DIAS/Arkade er fortsatt sentrale referanser.


- [ ] Kvalitetssikringsrapport for arkivskaper: innhold, proveniens, periodisering, dokumentkoblinger, avklaringer, bevis og formell aksept.
- [ ] Depotfaglig beslutningsflyt, revisjonshistorikk, godkjennings-/ferdigstillingsrapport, journalføring og sporbarhet til akseptert evidens.
- [ ] Videreutvikle eksisterende DIAS AIP-pakkemodul (ikke erstatte), med synlig/valgfri destinasjon, valgfri original SIP, arkivversjoner, manuelle tillegg og kuratert evidens; preflight, manifest, integritetskontroll og relevant PREMIS. Kontroller info.xml-feltverdier mot eksisterende Arkade 5-praksis.
- [ ] Rapport- og statistikkgrunnlag på tvers av uttrekk, system/leverandør, arkivskaper/-eier, år, volum, kvalitet og format; statistikk skal bare bygge på sammenlignbare tall med datadekning.

## Jobb, arbeidsflate og Windows

- [ ] Enkel modus: lesbar og rolig trinnvis flyt Source/info.xml → Work → Kjøring, valgfri jobbliste synlig i Kjøring, «Ny kontroll» uten sletting, direkte drag-and-drop for Source/Work/info.xml/.n5jobs, fullstendige kopierbare stier, fornuftige mappeforslag.
- [ ] DIAS: behold original info.xml som evidens; redigerbar arbeidskopi; synlig LABEL; koble LABEL/DELIVERYSPECIFICATION per valgt policy (standard True), senere global DIAS-profil med per-jobb-overstyring. Fremtidig CRM-metadata må inn i samme datamodell.
- [ ] Work-sikkerhet: identifiser samme/annen/ukjent Source i gamle og nye Work; tilby relevant jobbåpning eller avvisning; aldri slett eksisterende resultater; ingen ekstra Work/dwm-nivå.
- [ ] Sikre testrekkefølge, valgfritt automatisk åpnede resultat-/kjøre-/loggvinduer og selektiv stopp uten falsk «bestått».
- [ ] Vindu/Qt: persister størrelse/posisjon på laptop + ekstern widescreen, popup på samme skjerm som hovedvindu, korrekt grense ved topp/høyre hjørne, varselindikator for reelle konsollfeil og egen GUI-krasjdiagnostikk. Ikke behandle små DPI-geometrijusteringer som alvorlig feil.
- [ ] Bedre Kjøredetaljer, resultatvisninger per deljobb versus rå resultatfil, loggåpning; bevar historiske kjøringer.
- [ ] Parallellisere interne Noark-kontroller *senere*, med deterministiske resultater og bevart ekstern Arkade-kompatibilitet. Egendefinerte versjonerte filformatprofiler og AIP er egne utviklingssteg.

## Erfaring og distribuert forvaltning

- [ ] Lokalt erfaringsregister med maskinlesbare mønstre (først M300), versjonsavhengig faglig tolkning, merknadsforslag, eksplisitt kontrollørbeslutning og historikk.
- [ ] Fire forvaltningsnivåer: sentral felles GitHub-regelbase → depotpolicy → brukerpraksis → klientcache; planlegg depotserver og eventuell KDRS-flerdepottjeneste uten å binde koden til disse nå.
- [ ] Eksport/import mellom klienter med versjon, konfliktstrategi, anonymisering og eksplisitt publiseringsbeslutning. Ingen automatisk publisering av mottatte uttrekksfiler, personopplysninger, interne stier eller jobbvurderinger.

## Gjennomføringsregler

- Behold ett felles jobb-/Work-/resultatgrunnlag i Enkel og Avansert modus.
- Delta-ZIP direkte over sist committede versjon, bare komplette repo-filer og korrekte relative stier; korte versjonsriktige filnavn, ingen midlertidige README/patch-oppgaver.
- Bruk versjonstester som tåler nyere versjoner og unngå hardkoding av gamle releaseversjoner.
- Dokumenter både implementert omfang og kjent uferdig arbeid; full Windows `test.bat` utføres av utvikler før commit.

## Implementasjonsstatus a54 (2026-12-05)

Grunnlag: pushet a53-dokumentasjonscommit `8bbdb1af684a65260e860b3692bc64a4026687b6`.
Full a53-test er verifisert. A54 viderefører de avtalte elleve punktene; denne
statusen skiller konkret implementasjon fra lokal regresjon og gjenstående
praktisk akseptanse. Eksisterende krav og ToDo beholdes.

| Nr. | Status a54 | Gjenstår |
| ---: | --- | --- |
| 1 | Felles søkefane, kildeavkryssing, separat dekning og treff per kilde | Native Qt, større grunnlag, felt-/nivå-/arkivdelfilter i felles treffliste |
| 2 | Arkivkontekst fra eksakt objekthierarki og dokumentreferanser; utdrag, kilde og fil | Eksakt kobling av rot-XML-treff til arkivobjekt der dokumentert; flertydige/manglende koblinger må forbli synlige |
| 3 | Direkte verifisert dokumentåpning; valg av eksakt objekt ved flere referanser | Native dokumentviser og tilbakeflyt i praktisk test |
| 4 | Inventar, XML-størrelser, estimatintervall, Work-/tempplass og revisjonsbundet restarbeid | Kalibrering på representative datasett; gjenbruk av målinger på tvers av revisjoner, faktisk toppforbruk |
| 5–6 | A270/A280 registrert med avhengigheter og eksplisitte profilvalg; lokal operasjonstest mot syntetisk A260-grunnlag | Full registry-, executor-, runner-, logg-/PREMIS- og begge modusintegrasjoner |
| 7 | Felles sekvensiell flerjobbklargjøring, avbrudd/fortsettelse fra dokumentkontrollpunkt, grov resttid | Windows, omstart, store inventarer og normal kjøreplan; rot-XML-bygg er ikke filvis gjenopptakbart |
| 8 | Felles indeksstatus-/klargjøringsdialog fra begge modi | Permanente statuskolonner i hovedjobbliste, Oversikt og Kjøredetaljer |
| 9 | Dokumentert kravgjennomgang av NAV-01–54, ingen lukket på antakelse | Aktiv klasse/signal og praktisk akseptanse per NAV-punkt |
| 10 | Ny kompakt Innsyn-fane, kilde-/integritetsvalg, drabare lagrede splittere, status og paging | Resterende GUI-ToDo, vindusgeometri og alle eldre detaljflater |
| 11 | Setup-ressursgrenser og validering; separat policyrevisjon | Native Setup, lagring/omstart og full runner-test |

Isolerte regresjoner på tilgjengelig kildeutvalg: 176 kjørt, 166 bestått,
10 hoppet over, ingen feil. Dette inkluderer 10 nye a54-testtilfeller. Ikke
full `test.bat`; full repo-/Qt-/ijson-integrasjon og releaseporter gjenstår.
A270/A280 er utviklingsfunksjoner, ikke dokumentert releaseklare. Før neste
release-kandidat: gjennomfør praktisk integrasjon og prioriter åpne NAV-/GUI-krav.
Dersom mer implementasjon trengs, flyttes release-kandidaten i stedet for å
lukke krav uten evidens. Ingen reelle uttrekksdata eller målinger i repoet.


### a55 – oppfølging av valgfri indeksering

Implementert: separat statusprojeksjon for A270/A280 i Enkel og Avansert,
eksplisitt statuskontroll av alle jobber, indekskvitteringer og eksisterende
executor-/historikkspor ved ordinær etterarbeidskjøring. Status er sist undersøkt,
ikke kontinuerlig verifisert. Full Windows- og native Qt-regresjon, ordinær runner
med faktisk A250/A260, avbrudd/fortsettelse og bred NAV-/GUI-gjennomgang står åpne.
Ingen nye obligatoriske operasjoner eller normative kontroller.


### a56 – gjennomgang og neste prioritering

Alle 54 NAV- og 34 GUI-ToDo-ID-er er gjennomgått på krav- og
kodekartnivå. Matrisene viser per ID konkret relevant komponent/rute,
begrensninger og praktisk akseptanse. Ingen hele krav er lukket bare
fordi en modul eller test finnes. GUI-019: filtre på manglende/usikkert
grunnlag inkluderer uttrykkelig ukjent teknisk status og ukjent antall
vurderingspunkter, uten å inferere tekniske eller faglige beslutninger.
En skjult eller forelder som kun vises som kontekst kan ikke være vurderingsmål;
knapper og detaljer følger eksplisitt, fortsatt gyldig rad. Ingen
automatisk erstatning av et mistet vurderingsmål. Ny lokal visning av
a55-indekstider beholder rå UTC; indeksdetaljer tømmes uten entydig
valg. GUI-009: intern evidensviser har norsk Lukk.

Neste prioritet i a57: GUI-002/013/015/017/018/022/025 og åpne
høyprioriterte NAV-ruter; bevar funksjoner og alle relevante registre.
Særskilt praktisk akseptanse for GUI-019/008, A270/A280, null treff,
kildevalg, historikk og avbrudd/fortsettelse. Større ombygging eller
nye faglige analyser avgrenses fra GUI-konsolidering.

### a57 – konsolidering og overgang til praktisk akseptanse

Implementert: kompakt Analyse-rutenett og fjernet duplikat av resultatknapp
ved gyldig Analyse-rute; Start/Fortsett, Funnvurdering, eksisterende menyvalg
og omfang beholdes. Detaljer for jobb/plan/historikk, kontekstmeny i historikk,
Enter/dobbeltklikk med radvern i resultatdialog og skrivebeskyttet
Depotvurdering. Teknisk kjøringsstatus presenteres før identitetsfeltene.
Lokal geometri per Enkel/Avansert modus gjenbruker a14s lagringstimer;
Depotvurdering bruker felles panelorientering og eget splitterforhold.

Baseline a56: 5627 tester, 5576 bestått, 51 hoppet over, ingen feil.
A57 er et avgrenset konsolideringsincrement, ikke en ferdig release-kandidat.
Særlig åpne krav er full navigasjonsparitet, resterende dialoggeometri,
Windows/DPI/auto-tilpasning, felles orientering i alle relevante flater,
øvrige faglige sammendrag og full A270/A280-akseptanse. Bruk de eksisterende
54 NAV- og 34 GUI-ID-ene og registrer konkret praktisk resultat. Ved nye
blokkerende funn leveres små rettedeltaer; release-porten flyttes om nødvendig.



### a58 – kjøreplan før praktisk nykjøring

Pushet a57-baseline `e092cd8e9bc580b8fc08be5153f9d45365330546` med 5645
tester, 5593 bestått, 52 hoppet over, ingen feil, er verifisert.
Praktisk nyregistrering av flere jobber avdekket at indeksvalg og tidlig
ressursbehov ikke var synlige i Enkel steg 3. a58 kobler eksisterende
profil-/avhengighetsmodell, Source-inventar og ordinær preflight sammen.
Støtter samlet endring for eksplisitt valgte nye jobber uten ny jobbliste,
ny kontroll eller migrering av historiske jobber. Fullt planvalg beholdes ved
Basic-registrering med samme fire hovedkontroller. Neste port er fulltest,
praktisk nykjøring med/uten indeksvalg, og reell tids-/diskmåling.
Flerjobbprofilen omfatter registrerte tekniske kontrollvalg og A270/A280;
A210–A260 behandles fortsatt som avledet kjede. Ingen nye releasekrav lukkes.


### Oppfølging etter a58 – ressursundersøkelse og startvalg

Åpne høyprioriterte krav (2026-12-06), ikke implementert i a58:

- [ ] GUI-035: tre validerte og varig lagrede Setup-valg for tidlig
  ressursundersøkelse. Standard: automatisk bare når gyldig manuell
  undersøkelse mangler; alternativene er aldri og alltid automatisk.
  Gjenbruk krever komplett, uendret jobbliste-/kjøreomfang og relevant
  grunnlag. Ny kjøring eller endring ugyldiggjør tidligere godkjenning.
- [ ] GUI-036: samlet bekreftelse før start av én/flere jobber i begge modi.
  Forklar ressursarbeidet og estimatene, marker ukjent/utelatt undersøkelse,
  vis per-jobb-valg og tilby start med eller uten A270/A280, eventuelt avbrudd.
  Ingen skjult profilendring eller omkjøring av historisk kontroll.
- [ ] GUI-037: åpne startdialog før inventering, metadata først for hele
  utvalget, dokumenter deretter; kontinuerlig synlig fremdrift og fasevis
  avbrudd. Støtt start med bare uttrykkelig valgt A270 etter avbrutt
  dokumentundersøkelse, eller uten begge indekser. Stopp inventararbeider
  sikkert før oppstart, behold gyldige metadataresultater og ordinær
  preflight, og merk ufullstendige anslag. Ikke krev full dokumentinventering
  for ordinær start uten A280. Utelatte indekser forblir tilgjengelige som
  separat etterarbeid.
- [ ] Praktisk akseptanse: alle tre policyvalg, eksplisitt valgfri indeksering,
  komplett/delvis manuelt omfang, endret liste/plan/lagringsvolum, omstart,
  ny jobbkjøring og avbrudd; ordinær preflight og rapportbundet sikkerhetskontroll
  uavhengig av tidlig policy. Mål faktisk tid/plass mot anslag (GUI-031/032),
  og retest lagrede planer i begge modi. Test store/tregt lesbare uttrekk,
  fasevis avbrudd, ferdig metadata før dokumentfasen, ordinær start uten
  dokumentindeksering, full avbryt, responsivt GUI og fravær av konkurrerende
  kjørearbeidere eller foreldede inventarsvar.

Se [Dokumentfulltekst og indeksklargjøring](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md)
og [GUI-ToDo](GUI-TODO.md). GUI-001–037 og NAV-01–54 inngår i videre
praktisk akseptanse; eldre 34-punkts gjennomgang beholdes som historikk.


### a59 – fasevis ressursundersøkelse og eksplisitt startvalg

GUI-035–037 er implementert, ikke praktisk lukket. Tre validerte Setup-valg
styrer bare tidlig inventering. Manuelt grunnlag kan gjenbrukes innen samme
økt og uendret hel jobbliste; stat-verifisering av kjente filer/mapper kan
fortsatt kreve I/O, særlig på nettverksvolum. Ny jobbkjøring, endret plan eller
usikkert grunnlag avviser gjenbruk. Startdialogen åpner før inventar-I/O,
undersøker metadata for alle nye kjøreplaner før dokumentfasen, viser løpende
mål og støtter sikkert avbrudd med bare ferdige faseanslag beholdt.
Start med valgte A270/A280, bare valgte A270, uten begge, eller avbryt.
Eksplisitt endring lagres bare for valgte, ikke-kjørte jobber; bekreftelsen
opplyser at planendringen består også hvis senere ordinær preflight avbrytes.
Påbegynt jobb og kontrollpunkt beholdes. Ingen bypass av ordinær preflight
eller rapportbundet indeksstart. Ved «ikke automatisk» kan tidlig anslag være
ukjent, og faktisk indeksstart må fortsatt oppfylle alle sikkerhetskrav.

Neste praktiske port: gjennomfør punktene GUI-035–037 i begge modi, verifiser
manuell gjenbruk og avbrudd ved tregt disk-I/O, dokumenter faktisk tids- og
plassmåling. Behold alle tidligere GUI-/NAV-akseptansekrav. Ingen RC før
ordinær fulltest og praktisk regresjon på representative uttrekk.


### a60 – plassutnyttelse og responsiv Enkel-visning

Rent GUI-increment før praktisk flerjobbregresjon. Pushet a59-baseline
`e419392d54d0ea4fce50dec4dcd9f91e795e1733`: 5693 tester, 5638 bestått,
55 hoppet over, 0 feil. Steg 3 omgrupperer eksisterende kontroller og
indeksvalg, ressursinformasjon, vindusvalg, kjørehandlinger og fire faste
resultatinnganger. Sekundære handlinger finnes i Flere valg, uten ny
kjørevei. Ingen endring av a59s startdialog, planvalg eller sikkerhetskontroll.
Praktisk port: små og store skjermer ved angitte skaleringer, synlig
kjøre-/lagringsstatus, alle knapper og låseregler, modusbytte, manuell
geometri og deretter ordinær nykjøring av representative uttrekk. Se
GUI-002/012/017/025; 37 GUI- og 54 NAV-krav beholdes, ingen lukket ved kode alene.


### a61 – Avansert jobbmerking og indeksplanlegging

Pushet a60-baseline `57c172e97e5884fdb94d0f2a2b71a61d6a68d0df`: 5709 tester,
5652 bestått, 57 hoppet over, 0 feil. Bruk eksisterende kjøreplanlegger for
merkede jobber uavhengig av aktiv jobb; behold ordinære kjøringsknapper og
oppfølging. Direkte plan- og ressursvisning i aktiv jobb, lokal
kolonnesynlighet og Lagre som. Metadata- og dokumentanslag forblir estimater,
separat fra faktisk indeksstatus; historiske jobber endres bare via de
etablerte etterarbeidsrutene. Se GUI-003/012/031/032 og NAV-01–08/51.

Praktisk port: merking/filter/planomfang, aktiv jobb, modusbytte,
lagre/gjenåpne/lagre som, kolonnemeny etter omstart, korrekt avgrenset
ressursundersøkelse og indeksvalg. Fortsett deretter ordinær flerjobbregresjon
med representative uttrekk. Ingen RC før fulltest og praktisk akseptanse.


### Etter a61 – ergonomi i Avansert modus på én skjerm

Praktisk observasjon 2026-12-06: ny aktiv jobb-oversikt og jobbmerking er
synlige; mer plass i øvre høyre panel gir mindre plass til Aktivitet og
Systemlogg. Det er en avveining på én skjerm, ikke dokumentert tap av
funksjonalitet. Åpne forbedringer i [GUI-ToDo](GUI-TODO.md):

- GUI-038 (M): kompakter kontroll-/indeksvalg og ressursbehov, side om side
  ved tilstrekkelig bredde, behold status, fulle detaljer, advarsler og
  de fire faste hovedinngangene. Ingen endring av indeks-/kjørelogikk.
- GUI-039 (M): kompakt responsiv merkingsrad med kolonnevalg, antall og
  planleggerinngang; behold eksakt merket omfang, også ved filter.
- GUI-040 (M): retest og forbedre fleksibel paneldeling, egen aktivitetsvisning
  og gjenoppretting på én skjerm, med respekt for manuell plassering. Se også
  GUI-003/004/012/017/022. Ingen garanti om at alle paneler kan vise hele
  innholdet samtidig; scrolling er fortsatt gyldig reserve.

Fortsett praktisk flerjobbregresjon med a61 nå. De tre punktene er ikke i seg
selv blokkere for denne testen og fastsetter ikke neste versjonsnummer.
Ved senere implementasjon gjelder samme funksjons- og sikkerhetskontrakter;
registrer native akseptanse på små/store skjermer og ulike skaleringer.
Gjeldende samlet omfang er GUI-001–040 og NAV-01–54. Tidligere historiske
matriser og delresultater beholdes; ingen nye punkter er lukket.


### Etter a62 – startdialog, lesbarhet og målt ressursbruk

Pushet a62-baseline `45100fc2798718dfff73c9ad5b9a5bc1d28c530d`. Praktisk
automatisk ressursundersøkelse i Enkel modus fullførte begge fasene for
valgte jobber uten sperrer. Dette dokumenterer tidlig inventar, ikke
fullført A270/A280, full tekstdekning eller ordinær flerjobbkjøring.

- GUI-041 (L): norske bekreftelsesknapper ved enkelt-/flerjobbstart;
  behold alle eksisterende bekreftelser og avbruddsregler.
- GUI-042 (M): A-ID og norsk navn fra operasjonsregisteret i planvisning,
  interne navn i tekniske detaljer, uendret rekkefølge og deljobb-ID.
- GUI-043 (M): lesbare ressurskolonner med justerbare bredder og fullstendige
  verdier i detaljvisning; behold ukjent status, sperrer og synlige handlinger.
- GUI-031 (H, eksisterende): sammenlign anslått og målt tid og plass separat
  for A270/A280 og per jobb, med klart skille mellom nybygg, gjenbruk,
  avbrudd/fortsettelse og utelatelser. Vurder forbedring av intervallene
  først etter flere sammenlignbare målinger. Se indeksarkitekturen.

Fortsett praktisk flerjobbregresjon i a62. GUI-038–043 blokkerer ikke
denne kjøringen; sikkerhets- og integritetsfeil vurderes separat. Gjeldende
omfang er GUI-001–043 og NAV-01–54. Ingen nye punkter er lukket.


### Videre utviklingsområde: adaptiv ressurs- og ytelsesstyring

Status a62: kapasitet beregnes per volum; tidlige anslag bruker generelle
intervaller. A270: 0,5–30 MiB/s. A280: 0,1–2 s per kandidat og 2–50 MiB/s.
Resttid for A280 kan bygge på faktisk kontrollpunkt i samme indeksrevisjon.
Ingen dokumentert automatisk klassifisering av disk/transport, benchmark,
maskinkalibrering eller RAM-profil. Systemets tempområde brukes til
midlertidig dokumentkopi; varig SQLite-indeks ligger i Work.

| ID | Prioritet | Arbeid / akseptanse |
| --- | --- | --- |
| YT-01 | H | Ressursinventering: Source, Work og temp separat, volumidentitet, kapasitet, kjent medium/transport, CPU, tilgjengelig RAM og ukjent klassifisering. |
| YT-02 | H | Frivillig, avbrytbar og avgrenset måling av faktisk lese-/skriveytelse, småfil- og transaksjonskostnad. Syntetiske skriveprøver bare i godkjent scratch; aldri skrive til Source. |
| YT-03 | H | Adaptive A270/A280-intervaller per jobb og volum med målt I/O, filantall, XML-/dokumentbytes, format, parserkostnad og CPU; tydelig generelt reserveanslag. |
| YT-04 | H | Lokal målehistorikk, sammenlign forhåndsanslag med faktisk tid og plass; forbedre resttid under kjøring. Skill nybygg, gjenbruk og avbrudd/fortsettelse. |
| YT-05 | M | Setup – Ytelsesprofil (GUI-044/045): Automatisk, Treg disk/USB/nettverk, SSD/NVMe, Høy ytelse/RAM og Egendefinert. Lokale preferanser og synlig begrunnelse for effektiv profil. |
| YT-06 | M | Valgfri lokal SSD til scratch, dokumentkopier, parserresultat og staging; verifiser sikker overføring og varig checkpoint i Work. |
| YT-07 | M | Budsjettert RAM-cache, XML-buffer og SQLite-cache/mmap; vurder minnebasert staging som opt-in. Avgrens samlet ressursbruk og behold varige kontrollpunkter. |
| YT-08 | M | Felles ressursmodell for Siegfried, XML-analyse og andre deljobber; mål flaskehals før parallellisering og respekter eksisterende runner, avhengigheter og resultatintegritet. |

Anbefalt rekkefølge: YT-01–04 (måling og adaptive anslag), deretter
YT-05/06 (Setup og SSD), YT-07 (RAM-pilot) og YT-08 (øvrige deljobber).
Se [indeksarkitekturen](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md)
for teknisk kontrakt og akseptanse. Ingen versjonsnumre er fastsatt for
oppgavene. Alle er åpne. Praktisk a62-regresjon fortsetter; GUI-001–045
og NAV-01–54 beholdes.


### a63 – robust Work-publisering og gjenopptakelse

Praktisk flerjobbkjøring i a62: en analyse fullførte teknisk OK, men atomisk
utskifting av jobbdefinisjonen feilet med Windows tilgangsfeil 5. Årsak til
låsen er ikke fastslått. Ikke nullstill eller hopp over en deljobb bare fordi
kjøringshistorikken viser teknisk OK. a63 beholder atomisk filutskifting,
prøver på nytt ved kjente Windows-tilgangs-/delingsfeil og unngår unødvendige
omskrivinger. Ved vedvarende feil brukes bare kontrollpunkt med verifisert
identitet, konfigurasjon og gyldig kjøremarkør; usikker status krever ny
verifisering. To separate JSON-filer utgjør ikke en samlet transaksjon.
Retest midlertidig og permanent lås, omstart, feil etter teknisk OK, korrekt
låsing/frigjøring av GUI og «Fortsett og kjør resterende». Ferdige jobber
skal ikke startes på nytt. GUI-046/047 er under praktisk akseptanse;
GUI-001–047, NAV-01–54 og YT-01–08 beholdes. Ved videre YT-arbeid: gjenbruk
allerede eksisterende XML/XSD-ressursstyring (RAM, lagring og arbeidere),
med måling før utvidelse til A270/A280.

### a64 – målbar fremdrift og periodisk rapportering

GUI-048: felles per-deljobb-telemetri skiller mottatte livstegn fra økning
av målbart antall/prosent. Vis aktuelle tellere uten avrundingstap, ukjent
total når den mangler, målt økthastighet og forsiktig anslag på gjenstående
filbehandling. Ikke tell gjenopptatte eller allerede utelatte oppføringer
som ny økthastighet. A280 publiserer periodiske milepæler til eksisterende
kjørelogg uten endring av SQLite-kontrollpunkt. A270 kan vise faktiske
objekt-/feltantall med ukjent total; Siegfried kjente filantall.
Avsluttende kontroll, feil og autoritativt lagret fullføring er separate.
Retest alle live-flater og store syntetiske tellere, stillestående teller,
avbrudd, fortsettelse og overgang mellom jobber. YT-01–08 beholdes åpne.

GUI-049 (H): uavhengig skrivebeskyttet jobbvalg under aktiv kjøring.
GUI-050 (M): samsvar mellom fristilt vindustittel og faktisk jobbkontekst.
GUI-051 (H): fullstendig eller eksplisitt delvis ressursanslag før fortsettelse.
Alle tre er åpne; ingen ombygging av jobblåser eller planlegger i a64.
Gjeldende omfang: GUI-001–051, NAV-01–54 og YT-01–08. Ingen krav lukkes
på grunnlag av isolert test alene.


## Kandidat for a65 – felles filvisning, indeksstatus og utelatelser

**Beslutningsstatus:** Planlagt, utsatt og ikke bestilt for implementasjon.
Registrert i a64, 2026-12-06. Gjenopptas etter ny prioritering. a65 er et foreslått utviklingstrinn, ikke en bindende
versjon eller leveransedato. Denne planen endrer ikke kode, kjøreprofiler,
indekser, kontrollpunkter eller eksisterende kravstatus.

### Bakgrunn og avgrensning

Praktisk flerjobbregresjon har bekreftet teknisk fullføring av ordinær
arbeidsflyt med A270 og A280, og etterfølgende eksplisitt kontroll har vist
verifisert metadatagrunnlag og ferdigbehandlet dokumentinventar. Det er
ikke det samme som full søkedekning, faglig godkjenning eller ferdig
funksjonstest av Innsyn. Dokumentoppføringer uten ekstrahert tekst er
registrert med årsak. Søk, dokumentåpning, utelatelser og faktisk ressursbruk
må fortsatt kontrolleres. Større praktiske kjøringer med a64 kan gjennomføres
uavhengig av denne planen; ferdige jobber skal ikke omkjøres for å rette GUI.

Indeksstatus og ressursanslag er forskjellige fakta. Dagens sist undersøkte
indeksstatus kan forsvinne ved omstart fordi den holdes i GUI-minnet.
Dokumentstatus har per-uttrekk-filtrering etter én kategori om gangen, men
mangler en samlet utelatelsesvisning og direkte åpning fra filradene.
Felles filvisning skal bygge videre på eksisterende detaljviser og
Innsyn, ikke innføre parallelle filåpningsmekanismer.

### Planlagt omfang

| Nr. | Prioritet | Arbeidsoppgave |
| --- | --- | --- |
| 1 | H | Felles filåpningsmekanisme for hele DWM, med sikker intern/ekstern visning, eksakt filbinding og manuell «Åpne med …». |
| 2 | H | Setup – foretrukne visningsprogrammer per filtype, lokalt lagret på klienten. |
| 3 | H | Direkte dokumentåpning fra «Dokumentindeks – dekning og utelatelser», og direkte inngang til detaljert dekning fra indeksstatus. |
| 4 | H | Samlet filter «Uten søkbar tekst», med tydelig skille mellom terminale utelatelser, ubehandlede oppføringer og avgrenset tekst. |
| 5 | H | Felles dekning og utelatelser for valgt uttrekk, merkede jobber eller hele jobblisten. |
| 6 | H | Varig indeksstatus og automatisk, avgrenset statusoppdatering etter A270/A280 og ved gjenåpning av jobbliste. |
| 7 | M | Eksport av filtrert utelatelsesliste med årsaker og sporbar jobb-/filidentitet. |

### 1–3. Felles visning og åpning av filer

Omfatter originaldokumenter i Innsyn, internt produsert evidens og rapporter,
eksterne Arkade-/Siegfried-resultater, XML/XSD/JSON/JSONL/CSV, logger og
metadata, samt standarder og referansedokumenter. Kartlegg eksisterende
innganger og gjenbruk intern detaljviser, filbinding og sikker visningskopi.
Gjennomfør første integrasjon på dokumentdekning og eksisterende relevante
filruter; øvrige ruter får en eksplisitt migrerings-/retestliste. Behold
fire hovedinnganger og separat Innsyn, i begge modi.

| Handling | Kontrakt |
| --- | --- |
| Dobbeltklikk / Enter på entydig filrad | Åpne i foretrukket visning. På objekt-, jobb- eller historikkrad beholdes eksisterende detaljnavigasjon; ikke gjett fil. |
| Vis i DWM | Skrivebeskyttet intern visning når formatet faktisk støttes. |
| Åpne eksternt | Bruk konfigurert, tilgjengelig og tillatt visningsprogram eller systemstandard. |
| Åpne med … | Eksplisitt manuelt programvalg for aktuell åpning, uten å endre standard med mindre brukeren velger det. |
| Åpne filplassering | Vis den verifiserte filplasseringen i filbehandler, der tilgang er tillatt. |
| Kopier filsti / Egenskaper | Vis/kopier entydig sti og lesbare egenskaper, filtype, størrelse og tilgjengelig identitet/metadata. |

Synlige relevante knapper og felles kontekstmeny skal bruke samme
handlingskontrakt. Behold nøyaktig jobbkontekst, utvalgt dokumentobjekt og
filrevisjon. Der en fysisk fil har flere arkivobjektkoblinger, vis omfanget
eller krev entydig valg ved objektspesifikk navigasjon. Manglende, flyttet,
endret, sperret eller utilgjengelig fil skal gi tydelig melding; ikke åpne
en annen fil med likt navn. Gjenbruk eksisterende tilgangs-, kilde- og
integritetskontroller. Ikke åpne kjørbare filer eller aktivt innhold som
kode. Ingen eksternt program skal startes bare ved markering eller visning
av en tabell. Bruk eksplisitt, validert program og separate filargumenter,
ikke bygg en skallkommando av sti, metadata eller dokumentinnhold.

Setup skal tilby systemstandard, intern DWM-visning der støttet og
validerte lokale programmer per formatgruppe/filtype. Eksempelgrupper:
PDF, HTML, XML/JSON/JSONL/TXT/LOG/XSD, CSV/XLSX, bilder og DOCX/ODT.
Vis faktiske installerte/valgte programmer og håndter manglende program
med et eksplisitt alternativ. Eksempelvis Acrobat/Edge for PDF, Notepad++
eller VS Code for tekst og Word/LibreOffice/Excel for kontorformater, når
de er tilgjengelige. Preferanser, eventuell programsti og valg om å huske
manuelt program lagres lokalt, aldri i portabel jobbliste eller Source.
Intern PDF-/bilde-/kontorvisning er bare et langsiktig mål der støtte
mangler; ikke lov en universell intern renderer i første increment.

Ved eksterne programmer som kan endre filer, bruk en sikker, midlertidig
visningskopi av Source og autoritativ evidens, ikke åpne originalen for
redigering. Beskytt mot utilsiktet endring av originaler og varige
resultater; ikke påstå at en ekstern app er skrivebeskyttet bare fordi DWM
har en lesemodus. Verifiser filbinding, tilgang, diskplass, kopiopprydding
og behandling av skjermede opplysninger. Ikke svekk eksisterende Source-/
Work-grenser, autorisasjon eller integritetskrav for å muliggjøre visning.

### 4–5 og 7. Dekning, utelatelser og eksport

- Bruk eksisterende lagret A280-inventar og status, med valgt gyldig
  indeksrevisjon og jobbkontekst. Ikke ekstraher tekst eller bygg indeks
  på nytt for å vise en utelatelsesliste.
- «Uten søkbar tekst» samler ferdigbehandlede dokumentoppføringer uten
  lagret søkbar tekst. Vis «Venter» og «Avgrenset tekst» separat. Behold
  detaljkategoriene Ingen tekst, Ikke støttet, Kryptert, For stor,
  Ekstraksjonsfeil, Tidsgrense og Sperret oppføring. Skill blokkerte mapper
  fra kjente fysiske dokumenter; ikke anta antall filer i en sperret mappe.
- Vis eksakt jobb/uttrekk, fil, status, størrelse, teksttegn, årsak og
  tilgjengelig arkivkontekst. Vis indeksens dekning, status og tidspunkt.
  Samlet telling må være entydig per jobb og indeksrevisjon. Jobber uten
  verifisert grunnlag vises som ukjente/manglende, ikke som null utelatelser.
- Tilby enkeltuttrekk, valgte/merkede jobber og hele jobblisten. Filtervalg,
  sortering, totaler per kategori og sidestyring skal fungere også for store
  indekser uten å laste millioner av rader i GUI/minne. Vis valgt omfang.
- Direkte dokumentåpning bruker felles filviser fra punkt 1–3, også når
  dokumentet ikke har tekst. Manglende arkivkobling eller sperret fil skal
  ikke omgå sikkerhet; vis status og årsak. Ingen automatisk OCR eller
  nytt ekstraksjonsforsøk ved åpning av en utelatelse. OCR og eksplisitt
  gjenbehandling forblir egne oppgaver.
- Eksporter aktuell filtrert liste (fortrinnsvis CSV med tydelig omfang og
  eventuelt separat faglig lesbar rapport), ikke dokumentinnhold. Inkluder
  identitet, kategori, årsak, størrelse og relevant kontrolltidspunkt.
  Bevar korrekt tallgrunnlag ved eksport av alle sider; håndter CSV-felter
  og regnearkformler sikkert. Brukeren velger godkjent mål utenfor Source;
  ingen automatisk deling eller eksport til repository.

### 6. Varig og presis indeksstatus

Skille planlagt deljobb, teknisk kjørt, faktisk bygget, sist verifisert,
endret/utdatert, avbrutt/delvis, manglende og utilgjengelig indeks.
Gjenbruk A270/A280-resultater, kvitteringer, Work-historikk og verifisert
indeksrevisjon. En fullført arbeidsflyt er ikke alene bevis for aktuell
søkeindeks. Status fra en eldre kontroll skal merkes som sist verifisert
med lokal tid, og må ikke fremstilles som kontinuerlig live-verifikasjon.

Bevar gyldig statusgrunnlag i Work eller avled det fra eksisterende varige
kvitteringer; velg minst mulig nødvendig ny persistens etter gjennomgang
av gjeldende skjemaer. Status bindes til stabil jobbidentitet, Work,
Source-/rapportgrunnlag, indeksrevisjon og relevant policy. Flytting,
endring, frakobling, ny kjøring og manglende/ugyldig grunnlag håndteres
uten å tilordne en annen jobbs status. Lokal klientcache kan akselerere
visningen, men er ikke autoritativ. Ikke opprett en ny jobblisteversjon
bare for å lagre presentasjonsstatus.

Oppdater status automatisk etter avsluttet A270/A280 og gjenopprett siste
kjente status ved åpning/omstart; avbrutt eller feilet kjøring må også
synliggjøres korrekt. Gjenbruk billig kontroll av eksisterende kvitteringer.
Dyr inventar-/integritetskontroll utføres eksplisitt eller avgrenset og
asynkront med fremdrift og avbrudd, ikke ved hver GUI-tick eller radvalg.
Behold «Oppdater status alle» som eksplisitt verifisering, adskilt fra
forhåndsundersøkelse av ressursbehov og faktisk indeksbygging. Vis felles
status i Enkel, Avansert, kjøreplanlegger, indeksstatus og Innsyn.
Ingen automatisk ny indeksering når en statuskontroll mangler eller feiler.

### Akseptanse og gjenopptakelse

- Verifiser kilde-/Work-integritet og at gamle resultater og kontrollpunkter
  beholdes. Test intern visning, systemstandard, manuelt programvalg,
  manglende program, sperret/endret fil og sikker ekstern kopi.
- Test dokumentstatus med konstruert inventar som inneholder indeksert,
  avgrenset, ubehandlet, tomt, ikke støttet, kryptert, for stort,
  ekstraksjonsfeil, tidsgrense og sperret oppføring. Kontroller samlet
  filter, kategoritelling, paginering, flerjobbscope, filåpning og eksport.
- Retest indeksstatus etter fullført/avbrutt A270/A280, omstart, Work-flytting,
  frakobling, endret indeksgrunnlag og flerjobbkjøring. Bekreft at kontroll
  og åpning ikke starter noen ny analyse eller indeksering.
- Retest norske etiketter, kontekstmeny, Enter/dobbeltklikk og tilbakeflyt i
  begge modi, på små/store vinduer og flere klienter. Verifiser faktisk
  metadata-/fulltekstsøk, treffkontekst og direkte dokumentåpning separat.
- Gjennomfør full repository-preflight, `test.bat` og praktisk Windows/Qt-
  akseptanse før krav lukkes. Bruk syntetiske data i repoet. Reelle uttrekk,
  filstier, uttrekksstatistikk og skjermbilder beholdes i autorisert lokal
  testdokumentasjon.

Se [GUI-ToDo](GUI-TODO.md) (særlig GUI-015/016, 028–034, 049–051),
[detaljnavigasjon og innsyn](../gui/DETALJNAVIGASJON-OG-INNSYN.md),
[felles detaljviser](../gui/XML-JSON-OG-FOREKOMSTINNSYN.md) og
[indeksarkitekturen](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md).
Ved gjenopptakelse: sjekk siste branch, gjennomførte a64-kjøringer og
stående krav; avklar eventuell oppdeling av a65 før større GUI-endring.
Planen er registrert i den konsoliderte backloggen, uten nye GUI-/NAV-ID-er
eller endring av eksisterende matriser. GUI-001–051, NAV-01–54 og
YT-01–08 beholdes. Alle sju oppgavene ovenfor er åpne og utsatt.

## Praktisk akseptanse a64 – elarkivarens validerings- og kvalitetssikringsløp (2026-12-06)

**Status:** Praktisk gjennomgang avsluttet etter blokkerende lukkefeil i detaljviseren. Ingen ny implementasjon eller versjonsøkning er bestilt. Den tidligere a65-planen beholdes, med utvidelser og konkrete akseptansekriterier nedenfor. Neste utviklingsretning besluttes særskilt. Ingen av de nye kravene er implementert eller lukket ved denne dokumentasjonsoppdateringen.

### 1. Formål, grunnlag og beslutninger

Brukerperspektivet er en elarkivar, også en som har begrenset erfaring med Noark 5 og DWM, som skal kunne gjennomgå et faktisk uttrekk i Enkel modus, registrere faglige kommentarer og vurderinger underveis og ende med et forståelig, etterprøvbart rapportgrunnlag for kvalitetssikring, depotets beslutning og bevaring. Arbeidsflyten skal omfatte alle relevante Noark 5-spesifikke elementer, ikke bare de kontrollene som gir teknisk feil. Den er ikke begrenset til å kontrollere at programmet kan kjøres.

Praktisk grunnlag: flerjobbflyt med Noark 5-uttrekk, alle fire
kontrollgruppene og begge valgfrie indeksjobber (A270/A280).
Gjennomgangen omfatter GUI, generert KS-/depotrapportpakke og
Windows/Qt-feil. Konkrete uttrekksopplysninger og rå evidens beholdes
i autorisert lokal dokumentasjon utenfor repoet.

- Bruk ferdige Work-resultater og indekser; ingen ny hovedkjøring bare for å prøve en GUI-rute eller vurdere et funn. Source og autoritativ evidens endres ikke.
- Teknisk fullført, faktisk kontrollutfall, indeksdekning, faglig vurdering, innstilling og formelt vedtak er forskjellige tilstander. En kommentar er ikke automatisk en vurdering eller godkjenning.
- Behold Analyse og klassiske Resultatvisninger som komplementære arbeidsflater. Bygg et forståelig faglig inngangsnivå over eksisterende analyser, metadata, kontrollresultater, evidens og vurderingsregistre, ikke en ny parallell valideringsmotor.
- Etter at indeksplanen ble utvidet til tolv punkter, ble videre kodeutvikling satt på vent for å prøve den faglige arbeidsflyten steg for steg. De etterfølgende punktene er krav og observasjoner, ikke et vedtak om at alt skal leveres i a65.
- Ytterligere praktiske større indekskjøringer på to klienter var planlagt. Resultat fra disse er ikke dokumentert i denne gjennomgangen. Ikke bruk dem som bevis for ytelse, stabilitet eller release-akseptanse.

### 2. Praktisk verifisert indeksarbeid før faglig validering

Den ordinære flerjobbkjøringen er teknisk fullført for alle tre uttrekk, inklusive A270 og A280. Tidligere problem med midlertidig Work-publisering ble håndtert ved fortsettelse fra gyldig kontrollpunkt; se a63-status ovenfor. Det er ikke en fullstendig stresstest av Windows-fillåser eller av alle former for avbrudd.

Ved åpning av a64 og bytte mellom de ferdige jobbene viste Oversikt korrekt teknisk fullføring, men «Indekser – sist undersøkt» viste «Ikke undersøkt» for begge indekser. Dette er en forskjell mellom lagret kjøringshistorikk og den sist kontrollerte indeksstatusen i GUI, ikke i seg selv bevis for at indeksene mangler. Etter eksplisitt «Oppdater status alle» viste alle tre jobbene verifisert A270-grunnlag og ferdigbehandlet A280-inventar. Dokumentstatus for den første jobben viste at oppføringer uten tekst var registrert med egne kategorier og årsaker. Filteret «Ingen tekst» ga PDF-oppføringer med null ekstraherte teksttegn. Det er ikke fastslått at alle disse er skannede bilder; manglende ekstraherbar tekst er observasjonen. «Ikke støttet» er en egen kategori.

**Konklusjon:** Teknisk ferdigbehandling av indeksjobbene og eksplisitt statusverifisering er praktisk bekreftet for utvalget. Indeksdekningen er ikke 100 prosent, og gjennomgangen har ikke etablert full funksjonell akseptanse av metadata-/fulltekstsøk, treffkontekst og sikker dokumentåpning. Ikke bygg om ferdige indekser bare for å prøve bedre statusvisning. Ingen automatisk OCR eller gjenbehandling bestilt.

### 3. Foreslått faglig arbeidsprosess

| Fase | Elarkivarens spørsmål | Ønsket dokumentert resultat |
| --- | --- | --- |
| Identitet og omfang | Hva har vi mottatt, fra hvem, fra hvilket system og med hvilken Noark-versjon? | Entydig uttrekksidentitet, uttrekkstype, datakilder og kontrollgrunnlag. |
| Periode og arkivdeler | Samsvarer oppgitt periode, metadata om periodisering og faktisk observert aktivitet? | Sammenlignbar oversikt, kildebelegg, avklaringer per arkivdel. |
| Arkivstruktur og metadata | Er relevante objektnivåer, relasjoner, metadata og standardverdier forstått og kontrollert? | Versjonsbundet krav-/kontrolldekning, individuelle analyser, M-ID, forekomster og kommentarer. |
| Kontrollresultater | Hva er målt, hva er bestått/feilet/ikke relevant, og hvilke forhold trenger faglig avklaring? | Alle relevante DWM XPath-/Standard-/U1-/U2-, Arkade-, XSD- og formatkontroller, med presist omfang og evidens. |
| Dokumenter og innsyn | Stemmer filreferanser, dokumentinventar, formater, integritet og søkedekning? | Kobling til konkrete objekter/filer, lesbare resultater og sikker dokumentvisning. |
| Kvalitetssikring | Hvilke funn er vurdert, hvilke gjenstår, og hva må arkivskaper avklare? | Samordnede faglige vurderinger med sporbarhet, historikk, oppfølging og mottakervalg. |
| Rapporter | Hva skal arkivskaper og depot hver for seg motta? | Lesbare, kildebundne utkast og separat komplett internt evidensgrunnlag. |
| Depot og bevaring | Hva er akseptert, avvist eller uavklart, og hva inngår i bevaringsgrunnlaget? | Eksplisitt depotbeslutning og relevant dokumentasjon til eksisterende DIAS-/bevaringsløp. |

Dette er ønsket faglig arbeidsflyt, ikke verifisering av alle faser. Brukeren må kunne gå frem og tilbake uten å miste valg eller tidligere vurderinger. Ingen automatisk godkjenning eller AIP-produksjon som følge av åpning, kommentar eller rapportutkast.

### 4. Kronologisk praktisk gjennomgang og verifiserte resultater

| Test | Praktisk handling og observert resultat | Status / videre arbeid |
| --- | --- | --- |
| P01 | Enkel modus, Oversikt: alle tre ferdige jobber kunne velges, og ordinær teknisk fullføring ble vist. Indeksstatus falt tilbake til «Ikke undersøkt» etter gjenåpning. | Teknisk fullføring bekreftet; varig og presis indeksstatus mangler (6). |
| P02 | Indeksstatus → «Oppdater status alle», deretter Innsyn → dokumentindeksering → Dokumentstatus. Eksplisitt indekskontroll og filter på «Ingen tekst» fungerte. | Ferdigbehandling og årsakskategorier bekreftet; samlet utelatelsesfilter, flerjobbdekning, dokumentåpning og eksport gjenstår (1–7). |
| P03 | Analyse, hele uttrekket: struktur, perioder/år, standardverdier, PUID og skjerming vises. Brukeren måtte justere paneler og kolonner manuelt. Oppgitt periode i uttrekkets label og observerte år var forskjellige. | Arbeidsflate tilgjengelig, men ikke en tilstrekkelig faglig inngang for uerfaren bruker (13–15). Periodemotsetning er vurderingspunkt, ikke automatisk avvik. |
| P04 | Arkivstruktur: arkivobjekt og arkivdeler kunne åpnes ved dobbeltklikk. Teknisk XML-informasjon, direkte underobjekter, objektbundne DWM-funn og kommentarinngang var tilgjengelig. | Objektutforsker fungerer i prøvd rute; savner krav-/metadatakontekst og faglig oppsummering (16–17). Full nivå 1–9-gjennomgang ikke utført. |
| P05 | Valgt aktiv arkivdel, «Kommentar til valgt objekt…», typen «Avvik / begrunnelse». Kommentar om avleveringsstatus og behov for avklaring av periodisering ble lagret og vist med bruker/tidspunkt. | Lagring og lokal visning bekreftet. Ingen kommentarindikator i objektlisten; intern typeverdi `deviation` vises (18). |
| P06 | Analyse → Metadata og verdier → M051. Samme objektsystem-ID var dokumentert i konkret avvik. «Oppdater fra Work» og lenken til enkeltforekomst ga fortsatt ingen tidligere objektkommentar. | Manglende tverrvisningssynlighet bekreftet, ikke bevis for tapt kommentar. Ingen dobbeltregistrering (18). Dialogknappen `Cancel` er ikke oversatt. |
| P07 | Kvalitetssikring → Veiledet KS. Vinduet kunne ikke reduseres til ønsket høyde med tilgjengelig vertikal rulling; vurderingsområdet ble delvis utilgjengelig uten maksimering. | Ergonomisk mangel (19); teknisk vurdering kunne fortsette i fullskjerm. |
| P08 | Arkade N5.15 / M052: alle rapporterte forekomstene i den lokale testen ble åpnet enkeltvis med «Vis XML for valgt objekt». Nåværende XML viste «Under behandling» og tilhørighet til samme aktive arkivdel. | Samlet KS-vurdering «Krever avklaring» lagret med begge mottakervalg. Arkades opprinnelige XML-byteidentitet var ikke attestert; ikke påstå slik identitet. Objekt-/arkivkontekst måtte utledes fra XPath (20–21). |
| P09 | Arkade N5.22 / M053: første, midterste og siste av de rapporterte forekomstene ble undersøkt. De prøvde forekomstene hadde «Journalført» og tilhørte aktiv arkivdel. | Samlet KS-vurdering «Krever avklaring» lagret med begge mottakervalg. Tre stikkprøver er ikke individuell inspeksjon av samtlige forekomster. Sammenheng med M051/M052 registrert; ingen automatisk aksept av øvrige forekomster. |
| P10 | Neste veiledede funn var DWM-AVLEVERING-M053 med samme objektsystem-ID, felt/verdi og XML-linje som den første inspiserte Arkade-forekomsten. Etter «Vis XML for valgt objekt» viste DWM verifisert SHA-256 mot dokumentert XML-kilde. | Ett konkret sammenfall bekreftet. Dette attesterer ikke hele Arkade-grunnlaget eller full likhet mellom kontrollenes omfang. Ingen ny duplikatvurdering (22). |
| P11 | Fanen «Funn og vurderinger» viste først N5.15/N5.22 som «Ikke vurdert» selv om sammendraget viste lagrede vurderinger. «Oppdater fra Work» rettet statusene. Valg av N5.22 viste korrekt lagret tekst og status. | Lagring og gjenlesing bekreftet; automatisk oppdatering mellom fanene mangler (23). |
| P12 | «Funn og vurderinger» → `arkivdel_active_period`: samme aktive arkivdel, men tomt kommentarfelt og «Ikke vurdert» selv etter oppdatering. | Den tidligere objektmerknaden var ikke synlig som relatert merknad i KS (18). Dette er ikke nødvendigvis en manglende direkte KS-vurdering; status skal ikke arves automatisk. |
| P13 | KS → Arkivdeler: arkivdelene og statusene ble vist. Sluttkolonnen var tom for alle i det prøvde grunnlaget. Ingen visning av kontrollfunn eller tidligere kommentarer på valgt arkivdel. | Faglig arkivdeloversikt mangler (17/24). Skill manglende `arkivperiodeSluttDato` fra `avsluttetDato`, faktisk observerte år og mulig projeksjonsmangel. Ingen sluttdato skal konstrueres. |
| P14 | KS → Rapportutkast → Forhåndsvis utkast. Mottakerdialogen fant den lagrede objektmerknaden som egen «Depotmerknad». Begge mottakere ble krysset av; de to enkeltfunnsvurderingene ble samtidig beholdt. | Alle tre registrerte faglige tekster er tilgjengelige for mottakervalg uten dobbeltregistrering. Ikke samme som tre direkte KS-vurderinger. |
| P15 | Forhåndsvisning av KS-rapport til arkivskaper: korrekt funnopptelling og faglig tillegg, men ingen konkrete N5.15-/N5.22-tekster. Hele forhåndsvisningen ble kontrollert. | Forhåndsvisning er en oppsummering, ikke fullstendig rapport. Lesbarhet, layout, prosess og innhold (25–28). |
| P16 | «Generer KS-/godkjenningsrapport…» åpnet målvalg og bekreftelse; standardplassering var lite relevant Windows-rot. Eksport til valgt rapportmappe åpnet intern `index.html` i nettleser. | Rapportgenerering bekreftet. Eksportmappe og norske bekreftelser må forbedres (29). Faktisk rapportpakke kontrollert separat nedenfor. |
| P17 | KS → Alle tester: tilgjengelige tekniske test-/kildeposter for blant annet DWM XPath, Arkade, XSD og PRONOM. `kdrs.c13` – Mapper pr. status og type – var merket `ok`, mens M052-funn krevde avklaring. | `ok` på analyseutførelse betyr ikke nødvendigvis at alle observerte verdier er tillatte. Oversikten må vise resultater og kontrollsemantikk, ikke bare utførelsesstatus (30). |
| P18 | Dobbeltklikk på `kdrs.c13` åpnet hele `master-results.json` i skrivebeskyttet Detaljer-vindu, Struktur-fanen på rotobjektet `$`. SHA-256 samsvarte med lagret attest. | Kildeåpning bekreftet, men ingen direkte navigasjon til valgt testresultat (31). |
| P19 | Forsøk på å lukke Detaljer med «Lukk» og vinduets X ga gjentatte Qt/Python-unntak; vinduet lot seg ikke lukke normalt. Praktisk gjennomgang avbrutt. | Blokkerende feil (32). Klassiske Resultatvisninger og videre faglig validering ble ikke prøvd i denne avsluttende sekvensen. |

#### Faglig sammenheng og begrensninger

- **M051 – Arkivdelstatus:** En arkivdel med «Aktiv periode» inngår i avleveringen. DWM viser produksjonsverdi og et avleveringsfunn; KS har også en separat `arkivdel_active_period`-post som ber om faglig avklaring. Objektmerknaden ber arkivskaper forklare hvorfor arkivdelen ikke er avsluttet, og om uttrekket er fullstendig og avgrenset. Endelig aksept eller krav om nytt uttrekk er ikke besluttet.
- **M052 – Saksstatus:** Arkade N5.15 og DWM-avleveringskontroll må vurderes med bevart kildeidentitet. Den prøvde gruppen med «Under behandling» ble undersøkt i nåværende XML og knyttet til aktiv arkivdel. KS-vurderingen ber om avklaring av periodisering og uavsluttede saker.
- **M053 – Journalstatus:** Arkade N5.22 rapporterer «Journalført». Stikkprøver viste samme aktive arkivdel. KS-vurderingen ber om avklaring av registreringene i sammenheng med M051/M052. Bare dokumenterte stikkprøver og det konkret sammenfallende DWM-funnet er inspisert, ikke alle enkeltforekomster.
- **Versjon og normativ proveniens:** Analyse viste Noark 5.0 og standardverdier fra metadatakatalogen; kildevisningen for M051 viste samtidig `not_documented` for kildemanifest. I Veiledet KS var Noark 5.0 valgt referanseversjon for Arkade-funnene, ikke automatisk verifisert av Arkade-ruten. DWM-funnet viste bekreftet XSD-versjon og dokumentert XML-SHA-256. Behold disse forskjellene. Ikke utvid eller endre normative regler uten verifisering mot autoritative kilder. DAKM var ikke konfigurert i denne testen; ingen påstand om praktisk verifisert DAKM-innsetting.
- **Funnstatus:** KS viste flere tekniske funn totalt enn i gjeldende veiledede utvalg, mens kilde-/nivå-/vurderingsfiltre fremstod som «Alle». Den viste delmengden samsvarte numerisk med antall tekniske feil i rapporten, men årsaken til avgrensningen ble ikke kodeverifisert. «Feil først» må ikke umerkelig skjule øvrige kategorier; vis faktisk filter/sortering og gjenstående omfang. Rapporter funn, forekomster, tekniske testposter og samlings-/enkeltvurderinger som separate enheter.

### 5. Rapportleveranse – faktisk pakke kontrollert

Den lokalt eksporterte ZIP-pakken ble lest uten å endre eller publisere arkivmateriale. ZIP-strukturen bestod integritetskontrollen. Samtlige filer oppført under `published_files` i `evidensmanifest.json` hadde samsvarende SHA-256 og byteantall i pakken; dette verifiserer de publiserte filene mot pakkens manifest, ikke alle eksterne Source-/Work-kilder. Manifestet angir komplett rapporteksport, `UTKAST_IKKE_GODKJENT` og ingen automatisk godkjenning. Komplett betyr her komplett rapportpakke etter dens kontrakt, ikke faglig ferdig uttrekk.

| Leveranse | Kontrollert resultat |
| --- | --- |
| `index.html` | Intern inngang til KS-/depotutkast, JSON-oppsummering, manifest og separate faglige registre. |
| `ks-rapport-utkast.html` og `depot-rapport-utkast.html` | Forside/oppsummering, ikke de konkrete N5.15-/N5.22-kommentarene eller objektmerknadens tekst. |
| `ks-detaljer/side-*.html`, `depot-detaljer/side-*.html` | Begge KS-enkeltfunnsvurderingene med kommentartekst finnes hos begge mottakere. |
| `ks-funn.jsonl`, `depot-funn.jsonl` | Full funnmengde samsvarer med rapportens opptelling; N5.15/N5.22 har `requires_clarification`, lagret tekst og aktivt mottakervalg. CSV-filer er også levert; ikke full semantisk CSV-/regnearktest. |
| `ks-faglige-vurderinger.html` og `depot-faglige-vurderinger.html` | Objektmerknaden om aktiv arkivdel finnes i begge mottakerregistrene. Separate JSONL- og CSV-filer er levert. |
| `ks-delingsoversikt.json`, `depot-delingsoversikt.json` | Separate mottakeroversikter finnes. Hele pakkens innhold er internt; ikke send samlet pakke til arkivskaper. Full tilgangs-/skjermings- og mottakerisolasjonstest med ulike utvalg gjenstår. |

**Viktig konklusjon:** De to direkte KS-vurderingene og den selvstendige arkivdelmerknaden er bevart i den prøvde eksporten. De mangler samlet presentasjon i hovedrapporten og delvis i forhåndsvisningen. Dette er ikke dokumentert tap av kommentarer. Forhåndsvisningen erklærer selv at enkeltfunnene først blir tilgjengelige ved eksport; behovet er forhåndsvisning av det faktiske valgte rapportinnholdet, ikke å behandle eksisterende oppsummering som en full rapport. Generert depotforside og faglig register er undersøkt i pakken, men depotforhåndsvisning med egne mottakervalg er ikke praktisk prøvd i GUI.

### 6. Samlet utviklingsregister – punkt 1–32

Nummereringen nedenfor er utviklingsregisterets løpenumre, ikke nye formelle GUI-/NAV-ID-er. Eksisterende GUI-001–051, NAV-01–54 og YT-01–08 beholdes. Ved implementasjon kobles punktene til riktig eksisterende krav, og eventuelle nye ID-er tildeles etter gjennomgang av gjeldende matriser. Alle punkter er åpne. H = høy prioritet, M = middels, P0 = blokkerende praktisk feil. Det er ikke besluttet at alle 32 punkter skal inngå i samme versjon.

#### 6.1 Tidligere a65-plan – indeksarbeid (1–12)

De opprinnelige sju oppgavene har fortsatt tekniske kontrakter og akseptansekriterier i «Kandidat for a65» ovenfor. Følgende er den utvidede, sist diskuterte indeksplanen før faglig validering ble prioritert.

| Nr. | Pri. | Arbeid og akseptansekriterium |
| ---: | :---: | --- |
| 1 | H | Felles filåpningsmekanisme: gjenbruk verifisert filbinding, intern skrivebeskyttet viser og sikker ekstern kopi. Gjelder originaldokumenter, interne/eksterne evidensfiler, XML/JSON/rapporter/logger og faglige referanser. Dobbeltklikk/Enter bare på entydig filrad; «Vis i DWM», «Åpne eksternt», «Åpne med …», filplassering, kopier sti og egenskaper der relevant. |
| 2 | H | Setup: lokalt lagrede standardprogrammer per filtype/formatgruppe, systemstandard og intern visning når støttet, eksplisitt alternativt programvalg per åpning. Håndter manglende programmer; ikke start program ved markering eller åpne originaler i redigeringsmodus. Ingen universell renderer lovet. |
| 3 | H | Direkte dokumentåpning fra dekning/utelatelser, også PDF uten ekstrahert tekst, og direkte inngang til dekning fra indeksstatus. Behold objekt-/filidentitet, tilgang og årsak ved sperret fil. |
| 4 | H | Samlet «Uten søkbar tekst»-filter for ferdigbehandlede utelatelser. Avgrenset tekst er søkbar når tekst finnes; ventende oppføringer er ikke terminale utelatelser. Blokkerte mapper er ikke ukjent antall faktiske dokumenter. Behold årsakskategoriene. |
| 5 | H | Dekning og utelatelser for valgt uttrekk, merkede jobber og hele jobblisten. Per-jobb-/revisjonsidentitet, sidevisning og presis telling; manglende/usikker indeks er ikke null utelatelser. |
| 6 | H | Varig indeksstatus fra korrekt jobb-, rapport-, indeks- og policybundet grunnlag. Oppdater etter A270/A280, avbrudd/feil og gjenåpning. Vis sist verifisert tidspunkt, frakobling/endring og skille fra planlagt/kjørt og ressursanslag. Ingen kontinuerlig kostbar scanning eller automatisk nybygg. |
| 7 | M | Eksport av filtrert utelatelsesliste til CSV med jobb, fil, status, årsak, størrelse og relevant tidspunkt. Alle filtrerte sider; trygg CSV, eksplisitt mål utenfor Source og ingen dokumenttekst eller automatisk deling. |
| 8 | H | GUI-049: uavhengig jobbvalg for skrivebeskyttet innsyn mens en annen jobb kjører. Vis aktiv kjøring separat; bevar kjøre-/skrivelåser og sperr utrygge operasjoner. |
| 9 | M | GUI-050: fristilt kjøre-/statusvindu skal vise riktig faktisk jobbkontekst ved overgang mellom jobber; ingen foreldet tittel med ny jobbs data. |
| 10 | H | GUI-051: ved «Fortsett og kjør resterende» vis også det påbegynte jobbens gjenstående arbeid. Hvis anslag bare omfatter nye jobber, oppgi dette uttrykkelig; behold frosset plan og gyldig kontrollpunkt. |
| 11 | H | GUI-031: sammenlign anslått og faktisk tid og lagringsbehov per A270/A280 og jobb; skill nybygg, gjenbruk, avbrudd/fortsettelse og utelatelser. Vis usikkerhet og ukjent grunnlag. Ingen ny ressursbenchmark eller adaptiv RAM-/diskmotor i dette avgrensede incrementet. |
| 12 | H | Direkte start/fortsettelse av A270/A280 uten obligatorisk manuell prekvalifisering/forhåndsundersøkelse. Gjelder enkelt-/flerjobb og begge modi, også eksisterende Work. «Start / fortsett valgte» skal kunne brukes uten separat «Forhåndskontroll valgte». Ressursanslag er valgfritt; nødvendige sikkerhets-, kapasitets-, identitets-, policy- og integritetskontroller kjøres automatisk ved start. Ved reell sperre forklares årsaken; ingen bypass av ordinær preflight, avhengigheter eller krav til gyldig rapportgrunnlag. |

OCR, flere ekstraksjonsformater, portabel fulltekst, utvidet adaptiv I/O-/RAM-styring og større ombygging er fortsatt egne utviklingsområder. Praktisk søke- og dokumentåpningsakseptanse gjenstår uavhengig av disse.

#### 6.2 Faglig validering, GUI og rapportering (13–31)

| Nr. | Pri. | Arbeid og akseptansekriterium |
| ---: | :---: | --- |
| 13 | M | Automatisk kolonne-/panelbredde og fornuftig plassutnyttelse i Analyse og tilsvarende tabeller. Respekter og lagre manuelle justeringer; valg om standardoppsett, horisontal rulling og fullstendige lesbare verdier. Ikke la en enkelt lang verdi overta hele arbeidsflaten. |
| 14 | H | Faglig inngangsoversikt for uerfaren elarkivar i Enkel modus: identitet, system, Noark-versjon, type, periode, omfang, teknisk resultat, prioriterte vurderingspunkter, faglig fremdrift og neste naturlige handling. Samme underliggende grunnlag i Avansert; Analyse beholdes som utforskende visning. |
| 15 | H | Veiledet faglig gjennomgang fra mottatt uttrekk til rapport og depotinnstilling. Vis hele dekningsområdet, vurderte/ikke vurderte/avklaringspliktige punkter og lagrede kommentarer. Ikke tvangslås rekkefølgen, ikke hopp over relevante kontroller uten synlig grunn, ikke likestill kommentert med godkjent. Forklar den faktiske filteravgrensningen i Veiledet KS. |
| 16 | H | Faglig beriket Arkivstruktur på alle relevante Noark 5-nivåer: lesbare objekt-/hierarkidata, kravreferanser, M-ID, obligatoriske/betingede/valgfrie felt etter verifisert versjon, kontrollfunn, relaterte kommentarer og vurderingsstatus. Behold tekniske detaljer, søk og kildeinnsyn. Skill ukjent, ikke relevant og manglende. |
| 17 | H | Sammenlignbar arkivdeloversikt: navn, dokumentmedium, deklarert periode, opprettet/avsluttet, observert tidsspenn, objektantall, relevante kontrollfunn og faglige merknader. Manglende verdier må ikke konstrueres. Koble til objektutforsker og års-/periodeanalyse. |
| 18 | H | Felles synlighet av objekt-, metadata-, funn-, samlings- og KS-kommentarer på tvers av Analyse, Arkivstruktur, Resultatvisninger, KS og rapportering. Behold direkte/relaterte/arvede/underordnede merknader som forskjellige relasjoner med eksakt tilhørighet, avgrensning og proveniens. Vis boble/antall i relevante tabeller; norsk `Avvik / begrunnelse` fremfor `deviation`. Retest M051 fra objekt til konkret metadataforekomst og KS. Ikke kopier kommentarer eller overfør faglig status automatisk; ingen ny parallell database. |
| 19 | H | Responsiv KS-arbeidsflate med reduserbar høyde, vertikal rulling ved behov, drabare paneler og lagrede størrelser, slik at felt og lagringsknapper alltid er tilgjengelige. Retest laptop, stor skjerm og Windows-DPI. Håndter geometri separat fra programkrasj (32). |
| 20 | H | Lesbar kontekst i Veiledet KS: arkivdelnavn, relevant sak-/journalpost-ID og tittel, datoer, felt/verdi og tilknyttede kommentarer. Bruk identitetsverifisert hierarki; ukjent/flertydig kontekst skal vises slik. XPath, linje, system-ID, SHA og kontrollmotor under evidensdetaljer, ikke som eneste faglige forklaring. |
| 21 | H | Samlet inspeksjon av alle eller eksplisitt valgte forekomster i ett funn, med fremdrift, avbrudd, kildeverifisering, sidevisning og status per forekomst. Gjenbruk verifisert indeks når riktig grunnlag. Stikkprøve er ikke full kontroll; historiske linjeankre uten attest merkes. |
| 22 | H | Samordne sammenfallende DWM-/Arkade-funn og øvrige relevante motorer. Eksakt jobb/kilde/revisjon, kontrollsemantikk, objekt, felt, verdi og omfang må være dokumentert før gruppering; ulikt grunnlag markeres. Gi én eksplisitt faglig samlingsvurdering med synlige medlemsfunn, ikke automatisk statusarv eller sammenblanding av testmotorenes evidens. Behold de opprinnelige funnene, tell overlapp korrekt og unngå gjentatt faglig rapporttekst. |
| 23 | H | Oppdater KS-status, kommentarer, sammendrag og relevante filtre automatisk etter lagring og fanebytte. Den praktiske testen bekreftet gjenlesing via «Oppdater fra Work», så dette er en oppdateringsmangel, ikke påvist tap av data. Behold ikke-lagrede brukerendringer og valgt funn trygt. |
| 24 | H | KS → Arkivdeler skal fungere som samlet faglig arkivdelarbeidsflate, ikke bare liste og ny manuell observasjon. Vis 17/18, relevante KS-funn, vurdert/gjenstående, M051/M052/M053 og lenker til faktiske forekomster. Ingen dobbeltregistrering. |
| 25 | H | Rapportarbeidsflate som forståelig trinnvis prosess: mottaker, innhold, status/mangler, eventuell faglig innstilling, full forhåndsvisning, eksport. Skill rapportutkast og komplett intern evidenspakke; vis hvilke vurderinger som følger hver mottaker. |
| 26 | M | Full rapportforhåndsvisning i eget justerbart/maksimerbart vindu med rulling, lesbart side-/zoomoppsett og mulighet til å vende tilbake med valgene beholdt. Eksisterende forhåndsvisningsfelt har begrenset plass. |
| 27 | H | Lesbar faglig rapportering: arkivdelnavn, relevante titler/M-ID, norsk status og forståelig omfang før interne nøkler. Oversett `active`, `error` og tilsvarende på visningsnivå. Tekniske identifikatorer, interne stier og SHA-256 plasseres i relevant evidensvedlegg med sporbar kobling; ikke fjern originalbelegg. Mottakerens rapport skal ikke unødvendig eksponere interne stier eller data. |
| 28 | H | Forhåndsvis det faktiske valgte faglige rapportinnholdet, inklusive N5.15-/N5.22-lignende enkeltfunnsvurderinger og øvrige valgte merknader. Nåværende opptellingsvisning utelater enkeltfunn; faktiske eksporttekster var bevart i separate registre. For store rapporter: sidevis fullstendig innsyn i samme innhold og mottaker, tydelig avgrensning, ingen skjult avkorting. Samordne hovedrapport/vedlegg og kontroller innhold mot faktisk eksport. |
| 29 | M | Forslag til `Reports` i nærheten av jobblisten, ikke irrelevant Windows-rot. Bruk valgt jobblistes mappe eller relevant felles prosjektmappe (f.eks. søster til `Jobblister`), ellers egnet Work-nær mappe; synlig og endringsbart forslag, husk sist godkjent plassering lokalt. Ikke skriv til Source eller anta at en urelatert mappe er korrekt. Norske Ja/Nei/Avbryt i bekreftelsesdialoger. |
| 30 | H | Alle tester: skill utført/ikke utført/feilet utførelse, kontrollens faktiske observasjon eller avviksresultat, kilde-/omfangsdekning og faglig vurdering. Vis faktiske tellinger, relevante referanser, ikke relevant/ukjent og avvik der kontrollen dokumenterer dette. `kdrs.c13` kan ha vellykket analyse selv om uavsluttede saker er observert. Samme gjelder andre analyser som ikke selv er pass/fail-regler. |
| 31 | H | Fra hver konkret kontroll til dens faktiske analyseresultat, lesbare målefelt, tellinger per omfang, faglig forklaring og relevante vurderinger. Direkte lenke til underliggende evidens som sekundær handling; dobbeltklikk på `kdrs.c13` skal ikke bare åpne rotobjektet til hele `master-results.json`. Retest DWM XPath/Standard/U1/U2, Arkade og andre støttede kilder. |

#### 6.3 Blokkerende lukkefeil (32) – praktisk gjennomgang stoppet

**Punkt 32 (P0): Detaljer-dialogen kan ikke lukkes.** Reproduksjon i v0.2.7-a64, Enkel modus, på Windows:

1. Åpne en ferdig kontrollert jobb → Kvalitetssikring → Alle tester.
2. Dobbeltklikk `kdrs.c13` («Mapper pr. status og type»). Detaljer – `master-results.json` åpnes, Struktur-fanen på rotobjektet, med verifisert Work-fil.
3. Klikk «Lukk» nederst til høyre. Gjenta eventuelt med vinduets X. Begge lukkemåter er rapportert å feile, med låsing/krasj i arbeidsflyten. Gjentatte unntak ble skrevet til konsollen. Det er ikke dokumentert om hele prosessen avsluttet eller bare dialogen ble sittende fast; sistnevnte blokkerer uansett videre test.

Relevant teknisk traceback-utdrag (linjenumre gjelder observert versjon):

```text
File "gui_qt/detail_viewer_v027_a48.py", line 310, in reject
    self._dispose(); super().reject()
TypeError: Error calling Python override of QDialog::done(): 'NoneType' object is not callable

File "gui_qt/detail_viewer_v027_a48.py", line 314, in closeEvent
    else: self._dispose(); super().closeEvent(event)
File "gui_qt/detail_viewer_v027_a48.py", line 310, in reject
    self._dispose(); super().reject()
TypeError: Error calling Python override of QDialog::reject(): Error calling Python override of QDialog::done(): 'NoneType' object is not callable
```

**Undersøkelse før retting:** Traceback peker på dialogens `reject()`-/`closeEvent()`-livsløp, `self._dispose()` og Qt sitt kall til `done()`. Kontroller om en instansvariabel, signal-/callbackreferanse eller annen overskriving skygger for `QDialog.done`, og om oppryddingen kan kalles flere ganger eller mens en arbeider fortsatt er aktiv. Dette er en hypotese basert på traceback, ikke en kodeverifisert rotårsak. Ikke fang og ignorer unntaket som eneste løsning.

Separat ble det rapportert `QWindowsWindow::setGeometry: Unable to set geometry` for `extend_ks_status.<locals>.KsWorkshopDialogV33ClassWindow` på Windows. Geometri-/minimumsstørrelsesvarselet hører til punkt 19/eksisterende geometri- og DPI-krav. Det er ikke vist at geometri er årsak til lukkefeilen.

**Akseptanse:** native Qt-regresjon for Lukk, X, Escape og programmessig `reject()`/`done()` fra alle relevante filvisninger; både etter fullført innlasting og under avbrytbar innlasting, gjentatt åpning/lukking, lukking av forelder og ryddig worker-/signalopprydding. Ingen heng, traceback, uventet sletting, endring av Source/Work eller tap av vurderinger. Retest praktisk Windows/DPI, Kvalitetssikring → Alle tester, og øvrige ruter som bruker felles a48-detaljviser. Rett før ny praktisk gjennomgang som avhenger av denne viseren. Ingen rettelse er implementert i denne dokumentasjonsoppdateringen.

### 7. Status ved avslutning og gjenopptakelse

**Bekreftet i prøvd arbeidsløp:** ordinær teknisk flerjobbfullføring; eksplisitt indekskontroll; dokumentstatusfilter; bytte mellom ferdige jobber; arkivstruktur og objektmerknad; inspeksjon av M051/M052/M053-relaterte kilder med ovennevnte begrensninger; to KS-enkeltfunnsvurderinger med status «Krever avklaring»; gjenlesing etter manuell Work-oppdatering; mottakervalg og faktisk rapporteksport med begge enkeltfunnsvurderinger og objektmerknad i separate registre. Ingen formell innstilling eller depotgodkjenning ble registrert.

**Ikke ferdig:** fullstendig faglig validering av uttrekkene; komplett Noark 5-nivå 1–9-, krav-, metadata-, XPath-/Standard-/U1-/U2-, journal-, endringslogg-, dokument-, skjermings- og bevaringsgjennomgang; systematisk vurdering av alle resterende KS-funn; sammenfallende funn på tvers av kontrollmotorer; fullt metadata-/fulltekstsøk og dokumentåpning; klassiske Resultatvisninger i denne testsekvensen; separate depotforhåndsvisninger og mottaker-/delingsakseptanse; endelig depotinnstilling, beslutning og AIP. Det er heller ikke gjennomført ny full Windows `test.bat` eller en release-gate som del av denne dokumentasjonsoppdateringen.

Når arbeidet gjenopptas: verifiser siste branch og faktisk Work-/vurderingsgrunnlag, rett og retest punkt 32, åpne eksisterende jobbliste uten å omkjøre de ferdige jobbene og kontroller at de lagrede vurderingene fortsatt kan leses. Fortsett deretter med Resultatvisninger og individuell faglig kontroll av Noark 5-nivåer og kontrollresultater, før videre vurderinger og rapportarbeid. Prioriter elarkivarens helhetlige arbeidsprosess fremfor å behandle hver teknisk kildepost eller dupliserte forekomst isolert. Den fremtidige utviklingsrekkefølgen og versjonsfordelingen besluttes separat.

Relaterte dokumenter: [Noark 5 – faglig kontroll og rapportering](../quality/NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md), [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md), [GUI-ToDo](GUI-TODO.md), [Detaljnavigasjon og innsyn](../gui/DETALJNAVIGASJON-OG-INNSYN.md), [Felles detaljviser](../gui/XML-JSON-OG-FOREKOMSTINNSYN.md), [Dokumentfulltekst og indeksering](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md). Ved senere implementasjon oppdateres de relevante kanoniske kravmatrisene og arkitekturdokumentene. Denne delen bevarer det samlede praktiske erfaringsgrunnlaget uten å opprette nye konkurrerende kravregistre.


## Oppfølging av praktisk v0.3.0-gjennomgang (a6–a12)

Status gjelder levert kode og observerte arbeidsflater; ikke generell
Windows-/releaseakseptanse. Bruk eksisterende fag- og arkitekturdokumenter:
ingen ny separat versjonsplan før inkrement er avtalt.

| Tema | Status / neste akseptanse |
|---|---|
| Batch/DIAS, 19-deljobbsprofil | A6 levert; verifiser tvetydig/manglende metadata og valgt profil. |
| Kjøredetaljer, logg og A270/A280 | A7/a8 levert; kjøring og teknisk ferdigstatus observert. Test stopp/fortsett med kontrollpunkt i hovedjobb, lagret status ved gjenåpning og begge modi. |
| Ressurs-/ytelsesstyring | YT-01–08 beholdes. Mål lagringsflaskehalser og faktisk parallellitet med sammenlignbare grunnlag; ingen konklusjon om effektiv workerbruk fra annen deljobb. |
| Analyse/PUID, output og kopiering | A8–a11 levert; redundant knapp fjernet, kopifremdrift observert. A12 leverer modusknapp og toppstatus; praktisk Qt-test gjenstår. Overordnet layout/navn og tydelig kopivalg følges i GUI-ToDo. |
| Applikasjonsnøytralt formatregister | A12 leverer lokal `tmp/`, lesing av felles `fil/` fra DAKM, manuell-/regelklassifisering av UNKNOWN, separat Work-historikk og definisjonsforslag. Full akseptanse gjenstår. |
| Manuell offisiell PRONOM-identifikasjon | **Åpen:** direkte valg av eksisterende `fmt/` eller `x-fmt/` for UNKNOWN, uten tmp-omvei; original evidens beholdes. |
| Integrert supplert formatoversikt | **Åpen:** original/supplert gruppering, filtrering, avstemming, rapporter og kopihistorikk uten dobbeltelling. A12 har separat registerdialog. |
| DAKM master | **Åpen:** mottak/review av tmp-definisjonsforslag, tildeling av fil-ID, publisering, mapping og versjonsproveniens. Ingen automatisk opplasting av jobbdata. |

[Faglig kontrakt for formatklassifisering](../quality/NOARK5-KONTROLLNIVAER-OG-FILFORMATER.md),
[PUID/kopiering](../quality/NOARK5-PUID-OVERSIKT-KOPIHISTORIKK.md),
[indeksering](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md),
[GUI-ToDo](GUI-TODO.md). Full lokal `test.bat` og praktisk verifisering av
a12 gjenstår før commit. Teknisk ferdig kontroll er fortsatt ikke faglig
godkjent uttrekk.


## Oppfølging v0.3.0-a13

- Direkte manuell offisiell PRONOM-ID for UNKNOWN: implementert i DWM,
  versjonert katalog eller kildeverifiserte ID-er fra eksisterende kjøring.
- Supplert opptelling i den ordinære PUID-arbeidsflaten: implementert med
  separat original, tilordnet, omklassifisert ut og effektiv telling.
  Integrasjon i øvrige Analyse-/rapportvisninger og samlet effektiv
  kopihistorikk/formatregelvurdering er fortsatt åpen.
- Masterovergang tmp til fil: DWM-konsumenten leser godkjente koblinger
  fra digest-kontrollert DAKM-pakke og historiserer eksplisitt bruk.
  Masterens import, kvalitetssikring, ID-tildeling og publisering er
  videre DAKM-arbeid; ingen automatisk overføring av jobbdata.
- Praktisk a12-navigasjon og kopifremdrift observert. Full Windows-test,
  a13 GUI-akseptanse, flere omfang og masterpakke i faktisk drift gjenstår.

## Oppfølging v0.3.0-a16 (2026-12-11)

Levert: valg av ressurs-/startmodus, ikke-modal startplan, indeksstatus,
diagnostikk av endret Source, profilbasert kopimål, PUID-forsøkshistorikk
og manuell retry, adaptiv MAX-layout. Se JOBS-AND-BATCHES og PUID-kontrakten.
Praktisk akseptanse gjenstår.

Gjenstående: felles kontekstuell kjørelogg for alle operasjoner, også
tidlige avbrudd; automatisk ressursestimat med gjenbruk per uendret jobb
ved endret plan; disk-/volumregister og mottaksflyt/Robocopy;
masterpublisering av formatdefinisjoner; avklare dokumentkopier,
arkivversjoner og AIP-pakking i institusjonsprofil. Valideringsgrunnlaget
skal ikke endres av kopier eller faglig klassifisering.

## v0.3.0-a17 – ikke-modale ressurser og GUI

- Gjennomført i kode: felles ikke-modal ressurs-/indekskjede med kontrollert
  eier, ventende oppstart, vern mot konkurrerende hovedhandlinger, og
  dimensjoneringshjelper for Kopihistorikk, kjøreplan, indeksbatch,
  dokumentindeks/dekning og metadatasøk. Ingen endring av Source/evidens.
- [ ] Praktisk Windows- og nettverksakseptanse, begge modi og flerjobb:
  behold valgt scope ved jobbbytte; åpne ferdig jobb og historikk,
  avbryt fremdrift, prøv konkurrerende start, endret grunnlag, lukk/reåpne.
  Valider at øvrige skriveinnganger ikke kan konkurrere med levende Work.
- [ ] GUI-049 ved ordinær motor-kjøring og GUI-057 for alle øvrige flater:
  videreføres. Full DPI-/tema-/splitter-/geometritest og saklig kontroll
  av lange stier, lokal dato, tom/få/mange rader.
- [ ] Praktisk PUID-retry (changed, locked, missing, delvis/ingen kopier)
  og a14 klientmapping beholdes som akseptansepunkter.
- [ ] Felles kontekstlogg for alle operasjoner (a18 foreslått, ikke
  implementert i a17). Senere versjoner krever særskilt bestilling.


### v0.3.0-a21 – kontrollmotorer, evidens og dekning

- Implementert: A21-observasjonsprojeksjon over kanonisk v1, separat
  kjøring/motor/status/utfall/vurdering, SHA-bindende individuelle
  resultater, 54 Arkade-referanser, ukjent dekningsstatus, GUI-filter
  og direkte evidensinnsyn. Versjonsdelte referanser uten summering.
- Kilde-QA: 15 XSD-er, 3 ADDML-eksempler, 3 KDRS-kilder verifisert.
  Avgrenset faktisk XSD-validering og lxml-prober med valgfri SaxonC
  mot identiske normaliserte bytes. Historiske KDRS-avvik dokumentert,
  ikke endret. Full Saxon/KDRS-kjøring og paritetsvurdering gjenstår.
- Åpent: addml.xsd-proveniens, normativ tekst/kardinalitetsmatrise,
  komplett test-/M-ID-kobling, eksakt forekomst-/hierarki-/dokumentbinding
  fra alle kontrollmotorer, endebundet vurderingshistorikk, faktisk
  overlapp/differanse på felles belegg, år/perioder og storfil-QA.
  Eksisterende kontrollmotorer og Work-ledger beholdes. Ikke marker
  samlet a21-faglig akseptanse før de aktuelle delene er demonstrert.

### v0.3.0-a22 – faglig Analyse, arkivstruktur og KS

- Implementert: inngangsoversikt på felles valideringsflate, entydig
  arkivdelvalg og sammenligning av rapporterte perioder, år, objekter,
  direkte faglig fremdrift og kildebevis; beholdt nivå 1–9 og tidligere
  arbeidsflater. Ingen konstruert eller arvet status. Filtre for direkte
  vurdering, avklaring, sperrede registreringer og uavklart identitet.
- Implementert: eksakt arkivdel/avklaringsfilter på komplett KS-indeks,
  ulagret-vakt, rullbar editor og oppdatering etter lukking av KS.
  49-punkts sjekkliste og dokumentert DAKM-kobling er eksisterende
  funksjoner, ikke nye kontrollregler.
- Fortsatt åpent: helhetlig vurderings-/bobletellingsparitet på alle
  flater, eksplisitte tverrmotor-samlingskoblinger uten dobbeltelling,
  komplett forekomst/hierarki/år-kobling og større native Qt-/Windows-
  akseptanse, inkl. DAKM M051–053 fra objekt til KS. A21-restpunkter
  beholdes. Ikke marker alle GUI-001/002/014/019/021/023–027 ferdige.

### a23 – rapport, arkiveier og depotbeslutning

Punkt 25–29: implementert mottakeravgrenset frosset A32-pakke,
fullstendig sidevis forhåndsvisning og tekstvedlegg, eksport med ny
revisjons- og filkontroll, faktisk målåpning og husket rapportmål.
Faglig registrert arkiveierkorrespondanse og eksplisitt formell
depotbeslutning gjenbruker eksisterende rapportbundne registre.
Ingen ny Noark-kontroll eller automatisk godkjenning.

Åpent: full depotprofil/logo, valgfrie METS-felter og policy for
LABEL/DELIVERYSPECIFICATION, ytre/indre METS-kilder og strømmet
metadataimport, append-only arbeidskopihistorikk, selvstendig
brevmal, valgte dokumentvedlegg og skjermingspolicy; praktisk
native Windows/Qt og store autoriserte rapporter. Teknisk Full-
rapport og 47 Arkade-felt må retestes. AIP-/journalføringsintegrasjon
og bevaringsgrunnlag videreføres til a29. A21/a22-restpunkter beholdes.


### a24 – diskregister, portabilitet og global skriftstørrelse

Implementert: eksplisitt lett voluminventar, klientlokal GUID og logisk
UNC-identitet, serienummer/filsystem som kandidat (ikke identitetsbevis),
lokal SQLite-katalog med leveranse-ID og append-only filinventar.
Importer/eksporter versjonert katalogmetadata uten mapping eller
filinventardata; konflikt avviser import uten delvis endring. Fra begge
modi: Eksisterende jobber → Diskregister. A14s manuelle alias og Work-
gjenoppretting er fortsatt autoritative, ingen ny analyse eller stirevisjon.
Global SIARD-lik A−/A+/A0 med Ctrl-snarveier og per-bruker offset;
GUI-065/066. Praktisk test gjenstår på fysisk disk, nettverk og ny klient,
arbeidsflyt for representative systemuttrekk, native Qt/DPI og restart. Ukjent identitet blokkerer
leveransekobling. Volum-GUID alene er ikke global fysisk identitet.
Detaljert inventar er lokalt og ikke en ny Noark-kontroll eller AIP-manifest.
Full Work-migrering ved endret relativ struktur, generell alternativ
lagringsbackend og felles operasjonslogg for registerhandlinger gjenstår.


### a25 – fysisk arbeidsområde og verifisert overføring

Implementert: eksplisitt fysisk område, separat fra DWM Work;
registrering uten kopiering, rolle/profil-referanse og målvalg på flere
disker; frosset plan med SHA-256 og kapasitet, eksakt relativt utvalg,
Python/Robocopy og private mellomfiler, ingen overskriving, feil per fil,
avbrudd og verifisert nytt forsøk. Lokale og målspeilede manifest/logg/PREMIS,
kontekstlogg og uttrykkelig jobbtilknyttet Work-historikk (GUI-067).
Se `docs/storage/CUSTOM-WORK-AREA.md` og STORAGE-ROLES.md.

Åpent: native Windows-test av Robocopy /Z, langsti, nettverk, ekstern disk,
arbeidsflyt for representative systemuttrekk og full Qt-akseptanse; tverrklientgjenopptak ved endret
sti, dynamisk plass-/ytelsesmodell, full ACL/ADS/backup-/restore-policy,
felles portabel arbeidsområdekatalog og operasjonsloggdekning. Antivirus,
mottak og frigivelse fra karantene følger a26, bevaringsbeslutning a29.
Tidligere a24-restpunkter beholdes.

### a26 – status etter praktiske Work-/GUI-observasjoner

Implementert første trinn: tiltak for stabil knappestatus, LABEL ved registrering,
profilbasert avgrenset Work-undersøkelse, eksplisitt trygg gjenbruk,
resultatvisning uten automatisk filsystemovervåking, forklarende
planleggingsnavn og mottaksevidens. Se GUI-068–073 og STORAGE-ROLES.

- [ ] Praktisk Windows-/SMB-akseptanse: ny og delvis registrert jobb,
  feilaktig eller manglende identitetsgrunnlag, ferdig/avbrutt jobb,
  frakobling, LABEL ved gjenåpning, A270/A280 og laptop-layout.
- [ ] Videre mottak: flere SIP, dokumentert karantenefrigivelse, sikker
  dekryptering og utpakking med ressurs-/sti-grenser, faktisk AV-motor
  med sporbar logg og avbrudd. a26 registrerer tidligere utførte
  operasjoner med evidens, men utfører ikke disse operasjonene.
- [ ] Videre ressursstyring a27: adaptiv måling, sikker parallellitet
  og bred praktisk forhåndskontroll. Full norsk dialogdekning videreføres.
- [ ] a26-registreringsmarkør: avklar migrering mellom disker/klienter
  via eksplisitt godkjent identitetsprosess; aldri godta gammel ubundet
  XML-kopi som bevis på samme Source. Fullført/eksisterende jobb åpnes
  via eksisterende jobbregister, ikke som ny registrering.

### a27 – individuell Work i flerjobbsøk og a26-akseptanse (2026-12-12)

- [ ] GUI-074–076: profilbasert flerjobbsøk, inklusive alternativ
  content/_work; forslag om neste ledige aNN per uttrekk. Individuelt
  valg av eksisterende eller ny Work i samme import. Verifiser identitet
  før gjenbruk, behold jobb-UID, kontrollpunkt, historikk og resultater;
  ingen automatisk kontrollkjøring. Ny/eksisterende/konflikt skal være
  synlig før bekreftelse. Ingen skriverett ved søk.
- [ ] GUI-077: a26 GUI-akseptanse ikke bestått. På én klient veksler
  bredden til Kjør kontroll på nytt/Fortsett jobb uten statusendring,
  ikke observert på en annen klient. Undersøk konkurrerende
  oppdateringer, synlighet og layout; verifiser stabil geometri med
  faktisk Qt-regresjonstest og praktisk flerklienttest.
- [ ] GUI-078: gammel jobb viser fortsatt LABEL «n5-u-dok». Spor grunnlag
  og oppdater eksplisitt via korrekt jobbidentitet ved behov, uten
  ny kontroll eller omskriving av historisk evidens.
- [ ] Behold a27 YT-01–08 (ressursmåling, profil og parallellitet),
  men prioriter de rapporterte GUI-/Work-regresjonene i a27.


### a27 – leveransestatus (2026-12-13)

GUI-074–076 implementert første funksjonsløp: individuelle, kollisjonssikre
Work-forslag og eksplisitt gjenbruk gjennom eksisterende Work-register;
Source-profiler gjenbrukes i søk. GUI-077: identifisert konkurrerende
A15/A39/A40-synlighet og A15/A35-status; én aktiv eier per projeksjon,
stabil fontrelativ bredde og idempotent setter. GUI-078: eksplisitt
synkronisering av dokumentert LABEL. Punktene holdes åpne for praktisk
Windows-/SMB-test og eldre data.

YT-01 delvis: målt tilgjengelig klient-RAM, logiske CPU-er, ledig kapasitet
på Source og Work i eksisterende undersøkelsesworker. Klassifisering av
medium/transport og eget temp-volum gjenstår. YT-02–08 er ikke implementert
i a27; beholdes som prioriterte oppfølgingspunkter. Ingen benchmark eller
automatisk endring av parallellitet, ressursgrenser eller Source.

### v0.3.0-a28 – Work i Enkel (2026-12-13)

- [x] GUI-079: lokal mappestrukturprofil fra steg 2, nytt søk og veiledning
  uten treff. Samme valg brukes i Work-kontroll, jobblisteforslag og ny plan.
- [ ] Praktisk akseptanse i Windows, se GUI-079. Tidligere åpne punkter
  for flerjobber, LABEL, flimring og ressursmåling er ikke lukket av dette.

### v0.3.0-a29 – oppstartsidentitet og valgfri jobbliste (2026-12-13)

- [x] Lagringssekvens, verifisert Source/Work/plan og startkjede (GUI-080).
  Normal lagring er ikke grunnlagsendring. Ingen hopp over preflight.
- [x] Bevar aktiv Work-registrering og verifiserbart metadatautkast (GUI-081).
- [x] Rask vurdering for valgt A270, tydelig starttekst, rotidentitet og
  faktisk relevant mappe-/filmedlemskap; ingen automatisk Analyse etter feil.
- [ ] Full akseptanse på Windows og nettverksdisk. GUI-082–084 har
  restarbeid: ressursvisning, norsk språk, stabil layout, RAM-varsel,
  avstemming av estimatgrunnlag og operasjonsspesifikk dokumentmappe-preflight.
  Tidligere backlogpunkter videreføres uendret.

- [x] a29-r02: regresjon for Windows kort-/langsti i registreringsbevis
  og dokumentinventarets signaturavgrensning; reell mappeutskifting
  testes fortsatt. Full Windows-test.bat avventes.
