# Depotets sjekkliste og leveransedokumentasjon

## Avgrensning mot uttrekksspesifikk validering (2026-12-16)

Den generelle sjekklisten er et løpende KAI-depotarbeid og omfatter
hele innleverings-/depotprosessen, også andre uttrekkstyper. Noark 5-
valideringen gjelder det konkrete uttrekket og kompletterer sjekklisten,
ikke omvendt. Behold Noark 5-kontroller, måleverdier og egne faglige
vurderinger. Overlappende temaer kan dele evidens og lenker til samme
registrerte vurdering; et eksplisitt sjekklistesvar er ikke det samme
som en Noark-vurdering. Ikke automatisk oppfylling eller duplisering.

De to DOCX-utkastene på main er kontrollert mot tidligere registrerte
blob-hasher; A15 eksisterer (49 kontrollpunkter, 8 tekstfelt, 21 METS-felt).
Ikke revider katalog eller normative utsagn i workshopløpet.
Sjekklisten skal være tilgjengelig, eksisterende svar og begrunnelser
gjenbrukes og tas med i depotrapport etter relevant mottakervalg.
Synliggjør gjenstående punkter, ikke dokumentert og ikke relevant.
Full sjekkliste er ikke en generell sperre for workshop, godkjenning
eller v0.3.1. Depot må eksplisitt vurdere faktisk nødvendig grunnlag,
inkl. uavklarte forhold, avtale og institusjonens prosess; godkjenning
og klargjøring for DIAS AIP er adskilte. Videre helfaseintegrasjon
følger opprinnelig plan, ikke workshopkrav. Se QA-08–10 i backlog.

**Retning fra 2026-12-06.** Del av [DWM – faglig valideringsstrategi for Noark 5](../plans/NOARK5-VALIDERINGSSTRATEGI.md) for utviklingsløpet fra v0.3.0. Utgangspunktet er eksisterende sjekkliste, METS-kontekst, vurderingsregister og rapportering i v0.2.7. Dokumentet beskriver ønsket integrasjon, ikke en ny implementasjon, ferdig sjekklisteakseptanse eller ny normativ kontroll.

## 1. Sjekklistens funksjon og kilder

Sjekklisten er depotets overordnede faglige ramme for mottak, validering, kvalitetssikring, godkjenning og dokumentasjon for bevaring. Dokumentasjonen som arkivskaper leverer er en vesentlig del av grunnlaget for depotets vurdering, men er ikke i seg selv depotets svar eller godkjenningsbeslutning. DWM skal gjøre denne forskjellen synlig.

De to eksisterende kildedokumentene er begge foreløpige arbeidsutkast:

| Kilde | Rolle |
| --- | --- |
| [sjekkliste-mets.docx](../reference-material/checklists/sjekkliste-mets.docx) | Hovedgrunnlag: utvidet METS-header, leveransedokumentasjon, generelle kontrollpunkter, kontroll etter uttrekkstype, testing, oppsummering og godkjenning. Git-blob ved gjennomgang: `f3e80f63ea98ff9999965c226fb60ee9f99a0168`. |
| [sjekkliste.docx](../reference-material/checklists/sjekkliste.docx) | Eldre, mer forskriftsorientert utkast. Beholdes som kildereferanse og grunnlag for sammenligning, ikke en konkurrerende sjekkliste. Git-blob ved opprinnelig gjennomgang: `8740cefa2b11ee13112d3b68aac9981c4605a7c2`; gjeldende a24-blob med korrigert skjult hyperlenke: `6d557bb19e92b377582339cb1d631b75b645f9f5`. Sjekkpunkter og katalogidentitet uendret. |

Gjennomgått mot dokumentene på `main` 2026-12-06; samme referansemateriale finnes på `dev-0.2.7-alpha`. Ikke endre DOCX-utkastene som bieffekt av GUI-utvikling. Ny sjekklisteversjon, endrede spørsmål eller normative tolkninger avklares særskilt.

Arbeidsutkastene omtaler arkivlova, arkivforskrifta, bevaringsforskrifta, avtaler og dokumenterte depotprosesser. Henvisningene til arkivforskrifta §§ 23 og 26–34 er sjekklistens faglige og tekniske referanseramme; de statlige avleveringsbestemmelsene skal ikke automatisk presenteres som direkte bindende kommunale krav. Dette dokumentet er ikke en ny juridisk revisjon. Eksakt regelgrunnlag, lokale rutiner og avtaler må kvalitetssikres før nye bindende kontroller innføres.

## 2. Tre forskjellige typer opplysninger

| Arkivskaper – oppgitt/dokumentert | DWM – observert/verifisert | Depot – vurdert/besluttet |
| --- | --- | --- |
| Arkivskaper, arkiveier, innleverer, system og versjon, historikk | Kildebundne METS-felter og registrerte Work-opplysninger; synlige forskjeller | Verifisert identitet, proveniens og rolleforståelse |
| Innleveringsavtale og deklarert omfang | Faktisk pakke, inventar, metadata, arkivdeler, dokumenter | Samsvar med avtale og vurdering av ufullstendighet |
| Oppgitt uttrekks-/driftsperiode | Faktiske datoer og årsprofiler | Faglig vurdert periode, begrunnelse og eventuell oppdatert arbeids-LABEL |
| Produksjonsmetode, verktøy, konvertering og teknisk beskrivelse | Utførte kontroller, evidens, format, integritet og dokumenterte begrensninger | Vurdert tilstrekkelighet, tolkbarhet og bevaringsgrunnlag |
| Kjente avvik, kassasjon, sletting, skjerming og sikkerhetsopplysninger | Observerte funn, relasjoner, metadata og filer | Faglig vurdering, avklaring, forbehold og beslutning |

Behold opprinnelig dokumentasjon og kildenes forskjellige verdier. Ved manglende dokumentasjon: registrer hva som mangler, hva som er tilgjengelig, hvem som må avklare, og eventuell status/henvisning. Ikke fyll ut leverandørens forklaring ved å gjette fra en test eller etikett. En teknisk bestått kontroll kan gi relevant evidens, men kan ikke alene besvare om avtalt dokumentasjon, systemhistorikk eller leveranseomfang er tilstrekkelig.

## 3. Eksisterende implementasjon som skal gjenbrukes

Sjekklisten ble integrert i v0.2.1-a15. Se [eksisterende implementasjonsbeskrivelse](../history/alpha/v0.2.1/NOARK5-DEPOT-CHECKLIST-V021-A15.md). Dokumentert grunnlag er:

- 49 eksplisitte kontrollpunkter, 8 faglige tekstfelt og 21 METS-metadatafelt. METS-feltene i denne konkrete sjekklisten er ikke det samme som hele det større Arkade-/METS-metadataregisteret.
- Inngang i Resultatvisninger → Faglig vurdering → Depotvurdering → Sjekkliste / METS. Eksisterende kontrollpunkter og METS/kildedokumenter er separate faner. Ikke avvikle denne inngangen før ny integrasjon er akseptert.
- Eksplisitte svar `Ikke vurdert`, `Ja`, `Nei`, `Ikke relevant`; faglige tekstfelt, begrunnelser og uavhengig mottakervalg. `Nei`, `Ikke relevant` og faglige tekstregistreringer krever dokumentert begrunnelse etter eksisterende kontrakt. Ukjent/manglende grunnlag skal ikke bli `Ja`, `Nei` eller `Ikke relevant` automatisk.
- Append-only hendelser i `Work/noark5_evidence/depot_checklist_events_v021_a15/`, med bruker, tid, jobb-UID, rapportrevisjon/SHA-256, katalogversjon, kontrollpunkt-ID, omfang og eventuelt arkivdelens system-ID, svar, begrunnelse og rapportmottaker. Historikk bevares ved nytt svar. Ny revisjon eller endret katalog gir ikke automatisk videreføring av gamle svar.
- METS-panel med Work-registrerte opplysninger og SHA-256-verifisert bevart `info.xml` som separate kilder; original Source er ikke skrivemål.
- Eksisterende rapporttjeneste og mottakervalg for KS/depot. Sjekklistens oppsummeringer er supplement og henvisning til lagrede faglige vurderinger, ikke nye kopier av originale Noark-funn. Dagens rapportkontrakt og historikk bevares.

Relevante eksisterende moduler er `gui_qt/checklist_v021_a15.py` og `noark5_workflow/reporting/qa_checklist_v021_a15.py`. Eksakt aktiv a64-runtime, adaptere, feltkontrakter og faktisk rapportintegrasjon kontrolleres i kode før endringer. Dokumentasjonen av a15 alene er ikke en ny praktisk a64-/v0.3.0-verifikasjon.

## 4. Sjekklisten som tverrgående ramme i det nye hovedvinduet

Den nye hovedflaten har seks faser. Sjekklisten skal være tilgjengelig fra alle fasene, med relevante punkter der operatøren arbeider. Under Godkjenning vises hele listen samlet. Brukeren skal ikke behøve å gjøre den samme faglige gjennomgangen to ganger.

| Område i eksisterende sjekkliste | Primær fase og kobling til øvrig gjennomgang |
| --- | --- |
| METS-header, leveranseidentitet og roller | **Leveranse:** dokumentert original, registrert Work og eventuelle forskjeller. Periodefelt tas opp igjen under Periode. |
| System-/leverandørhistorikk, uttrekksmetode, driftsperiode, kjente avvik | **Leveranse**, senere utdyping i Innhold, Sammenheng og Periode. Behold arkivskapers forklaringer og depotets egne vurderinger separat. |
| Opplysninger som følger innleveringen (§ 23) | **Leveranse**, med innholdsbeskrivelse fra Innhold, periodedata fra Periode og dokumentasjon av tilgang/kassasjon/sikkerhet fra relevante områder. |
| Arkivpakkens innhold (§ 26) | **Leveranse**, supplert med faktisk inventar, kontroller, teknisk beskrivelse, sjekksummer og avtaleavstemming fra Innhold/Sammenheng. |
| Godkjenning og ny/korrigert pakke (§ 27) | **Godkjenning:** restavvik, årsak, tilstrekkelighet, avtale og beslutning. |
| Noark 5 (§ 28) | **Innhold og Sammenheng:** nivå 1–9, kontrollfunn, krav, faktisk metadata-/relasjonsdekning og faglig behandling. Samlet vurdering under Godkjenning. |
| Strukturerte databaser/SIARD (§ 29), øvrige uttrekk | **Leveranse og Sammenheng**, når relevant etter avtale og pakketypen. Et supplerende databaseuttrekk kan være relevant også ved Noark-leveranse. Ikke anta at alt utenfor Noark alltid er irrelevant. |
| Filformat og konvertering (§ 30) | **Innhold**, særlig Dokumentobjekt og Dokumentfil; vurder formatdokumentasjon og informasjonstap, ikke bare PUID-identifikasjon. |
| Tegnsett (§ 31) | **Sammenheng:** identifikasjon, faktisk lesbarhet, dokumenterte konverteringer og avtaleavvik. |
| Teknisk beskrivelse (§ 32) | **Leveranse og Sammenheng:** struktur, relasjoner, tolkning/presentasjon, filformater og menneske-/maskinlesbarhet. |
| Koblinger og filstier (§ 33) | **Innhold og Sammenheng:** dokumentkjede, referanser, relative stier og dokumentasjon av produksjonsendringer. |
| Kryptering og passordvern (§ 34) | **Innhold**, særlig Dokumentfil, og **Godkjenning** ved avtalt særhåndtering. Skill passordvern, ikke støttet format og andre årsaker til manglende tilgang. |
| Andre sjekkpunkter | **Leveranse/Innhold/Sammenheng:** dokumenterte endringer, integritet, virus-/skadevarekontroll etter depotets rutine, omfang/filantall og kjente avvik. Hvis kontroll ikke er utført eller dokumentert, skal dette fremgå. |
| Testing av innleveringen | **Godkjenning og Rapporter:** hvilke verktøy, versjoner, kontroller, omfang, funn og begrensninger som faktisk inngår. |
| Oppsummering og godkjenning | **Godkjenning og Rapporter:** samlet faglig vurdering, forbehold, dato, saksbehandler, depot og eksplisitt konklusjon. |

Koblingen er et forslag på områdenivå. Før implementasjon kartlegges alle eksisterende kontrollpunkt-ID-er, tekstfelt og METS-felt til primær plassering, relaterte faser, relevant jobb-/arkivdelomfang, dokumentasjonskilder og tillatte vurderingshandlinger. Ikke opprett nye punkt-ID-er bare for å vise samme punkt under flere faner. For en fullstendig liste må faktisk katalog og DOCX-kilde avstemmes. En ny GUI-visning skal ikke endre kontrollspørsmålenes mening.

### 4.1 Leveranse – før innholdsgjennomgangen

Start med forståelig oversikt over:

- identitet og mottatt pakke (METS, avtale, mottaksopplysninger, arkivskaper, arkiveier/råderettshaver, innleverer og bevaringsinstitusjon);
- arkivsystem og versjon, leverandør-/systemhistorikk, migreringer, uttrekks-/produksjonsverktøy og metode;
- deklarert periode, leveransetype, avtalt innhold, produksjonsdokumentasjon, kjent kassasjon/sletting, avvik, personopplysninger og informasjonssikkerhet;
- faktisk mottatt dokumentasjon, manglende opplysninger, henvisning til dokument eller arkivskapers svar.

METS LABEL, `DELIVERYSPECIFICATION`, `OBJID`, `CREATEDATE`, `STARTDATE`, `ENDDATE`, `ARCHIVIST`, `IPOWNER`, `SUBMITTER`, produsent/verktøy, øvrige roller og avtaleopplysninger skal vises separat når dokumentert. Ikke utled andre metadatafelt fra LABEL hvis egne verdier finnes; vis avvik og usikkerhet. Perioden registreres her som deklarert/foreløpig, og ferdigvurderes i Periode.

En fremtidig dokumentliste for leveransen bør gjenbruke eksisterende dokument-/kildereferanser, med identitet, type, mottaksdato, kilde, proveniens, versjon, status og trygg lesetilgang der tilgjengelig. Konkret arkitektur og behov for registrering av nye dokumenttyper avklares senere. Ikke legg arkivskapers originale dokumentasjon inn i en ny parallell datalagring uten dokumentert behov.

### 4.2 Innhold, sammenheng og periode – vurder underveis

I de ni nivåene og tverrgående kontroller vises relevante sjekkpunkter ved siden av den faglige konteksten. Eksempel på Dokumentfil: formatidentifikasjon, dokumentert formatinformasjon, konvertering, integritet og kryptering. Elarkivaren kan åpne punktet, se eksisterende svar og begrunnelse, undersøke dokumenterte kontrollresultater og forekomster, og lagre eller oppdatere et eksplisitt svar. Punktet skal få samme status i samlet sjekkliste.

En evidenslenke eller et faglig forslag er ikke automatisk besvarelse. En filformatidentifikasjon beviser ikke at formatet er egnet eller at konvertering har bevart all informasjon. En fullført tekstindeks beviser ikke at alle dokumenter er lesbare. Fravær av teknisk avvik beviser ikke komplett leveranse. Virus-/skadevarekontroll må ha faktisk dokumentasjon fra utført kontroll eller depotets rutine; ingen grønn status bare fordi DWM-jobben er ferdig.

Sjekkpunkter om periode, sammenheng og omfang kan først avsluttes når relevant grunnlag er vurdert. Ved dokumentert omfangs- eller kildeendring skal avhengige punkt kunne identifiseres som behov for ny vurdering; ikke overskriv tidligere historikk. Endelig periodevurdering gjøres som beskrevet i [valideringsstrategien](../plans/NOARK5-VALIDERINGSSTRATEGI.md), med separate originalverdier og faglig vurdering.

### 4.3 Godkjenning – samlet sjekkliste, restarbeid og beslutning

Vis alle relevante sjekkpunkter, svar, fritekst, evidens, vurderingshistorikk og mottakervalg i én samlet visning. Gjør gjenstående, begrunnede ikke-relevante punkter, ukjent grunnlag og avklaringsbehov synlige. Filtrering må ikke skjule gjenstående omfang. Brukeren kan gå direkte tilbake til kilden og relevant fase/forekomst.

Sjekklistebesvarelse er ikke identisk med faglig gjennomgangsstatus, teknisk kontrollutfall eller depotbeslutning. Skille mellom f.eks. et eksplisitt `Nei` med dokumentert og akseptabelt avvik, et uløst forhold som må avklares, og et punkt som ennå ikke er vurdert. Samlet fremdrift skal ha definert nevner og skille tekstfelt fra kontrollpunkter. Ingen automatisk aksept av en arkivdel fra en beslutning på uttrekksnivå.

Avklaringer med arkivskaper skal på sikt ha sporbar referanse til faktisk spørsmål/funn, svar, ansvar og reststatus. Behov for ny/korrigert pakke håndteres som en eksplisitt faglig beslutning, med egen kilde/revisjon og historikk, ikke ved å nullstille gammel jobb eller omskrive originalmaterialet. Krav til godkjenningsmyndighet, signering, eventuell behandling av ikke-godkjent pakke og AIP-finalisering må avklares særskilt med depotets rutiner. Ingen automatisk destruksjon eller publisering.

## 5. Felles data, vurderinger og sporbarhet

Gjenbruk eksisterende sjekkliste- og fagregistre, kontrollresultater, periode-/depotvurdering og rapporttjeneste. Ikke lag en ny sjekkliste per fane eller en ny databank som kopierer kommentarer. En vurdering kan være relevant flere steder, men har samme autoritative identitet og historikk. En sjekkpunktbesvarelse kan referere til en eksisterende faglig vurdering eller kontrollforekomst; den er fortsatt et eget eksplisitt svar i det korrekte omfanget. Full referansekobling er et utviklingsbehov, ikke en påstand om at eksisterende a15-skjema allerede støtter alle slike lenker.

Ved detaljdesign må vi sikre dokumentert jobb- og rapportrevisjon, kildeidentitet, katalogversjon, faktisk omfang, bruker/tid, begrunnelse, eventuelle relaterte vurderings-/evidensreferanser, gjeldende status og historikk. Kildedata fra ulike revisjoner sammenstilles ikke uten kontrollert binding. Faglige kommentarer, svar og beslutninger arves ikke automatisk til andre omfang eller nye uttrekk. Mottaker-/tilgangsvalg skal være eksplisitte og sikkerhetsbevisste.

## 6. Rapportering og bevaring

Sjekklisten inngår i godkjenningsgrunnlaget og dokumentasjonen som følger bevaringsløpet, sammen med leveranseopplysninger, innholdsvedlegg, tekniske kontroller, periodevurdering, faglige avklaringer og depotets eksplisitte beslutning. Bruk eksisterende KS-/depotrapportmotor og rapportmanifest, med nødvendige verifiserte utvidelser. Skill følgende:

| Dokumentasjon | Innhold / mottaker |
| --- | --- |
| Mottatt dokumentasjon | Arkivskapers opprinnelige opplysninger og dokumenter, med proveniens; bevares separat fra depotets fortolkning. |
| KS-rapport | Spørsmål, avvik, avklaringsbehov og valgte sjekklistekommentarer til arkivskaper. Ikke automatisk hele internpakken. |
| Depotrapport / godkjenningsgrunnlag | Sjekklistens svar og begrunnelser etter valgt innhold, teknisk evidens, faglig gjennomgang, innholds- og periodevedlegg, avklaringer og eventuell innstilling. Utkaststatus frem til eksplisitt beslutning. |
| Formell godkjenningsdokumentasjon | Beslutning med riktig omfang, identitet, dato, ansvarlig, begrunnelse og eventuelle forbehold; ingen automatisk godkjenning ved rapporteksport. |
| Bevaringsgrunnlag | Dokumentert valgt leveranserevisjon, relevante originale kilder og vurderinger, rapporter og sporbar beslutning, til videre DIAS/AIP-prosess. |

Forhåndsvisning og eksport må bruke samme valgte innhold og mottaker, også for sjekkpunktkommentarer og relaterte faglige registreringer. Sjekklisten kan inngå som en samlet seksjon/vedlegg, med lenker til andre vedlegg fremfor gjentakelse av alle funn. Endelig rapportformat og om sjekklisten blir eget vedlegg eller del av godkjenningsdokumentet avgjøres ved sammenligning med depotets praksis. Vis manglende grunnlag og uavklarte punkter i rapportutkastet. Intern evidens og skjermede opplysninger deles ikke ukritisk.

## 7. Innfasing og akseptanse

Sjekklisten er med som konsept og stabil inngang fra første design av v0.3.0. Full integrasjon kan komme senere enn første GUI-inkrement; eksisterende sjekkliste er tilgjengelig mens ny funksjonalitet innfases. Første konkrete arbeid avklares sammen med valideringsstrategien. Ingen nye normative kontrollpunkter, endret sjekklistekatalog eller automatiske svar innføres bare for å realisere navigasjonen.

Akseptansekriterier:

- Alle 49 eksisterende kontrollpunkter, 8 faglige tekstfelt og 21 METS-felt er fortsatt tilgjengelige, med opprinnelig mening, identitet og dokumentert omfang; avvik fra katalogen krever egen godkjent beslutning. Den konkrete ID-kartleggingen verifiseres mot faktisk kode og kilder.
- Svar lagret fra en relevant fase kan leses og oppdateres i samlet sjekkliste og eksisterende relevante arbeidsflater uten duplisering. Samme kilde og rapportrevisjon gir samme faktiske svar. Historikk og begrunnelser bevares ved gjenåpning og revisjon.
- Prøv positive og negative svar, ukjent/ikke vurdert grunnlag, begrunnet ikke relevant, fritekst, dokumentasjonsmangel, arkivdel og hele uttrekket, samt overgang til ny leveranserevisjon. Test ingen automatisk statusarv, ingen feiltilknytning og ingen omskriving av Source.
- Retest mottatt METS mot Work, separat LABEL og øvrige identitets-/periodefelt, kildehash og avviksvisning. Test kilde- og dokumentåpning samt retur til samme kontekst.
- Retest mottakervalg, faktisk forhåndsvisning, sjekklistens plass i rapport, manifest, skjerming og mottakerisolasjon. Utkaststatus og restavklaringer skal være forståelige. Kontrollert godkjenning og AIP er separate, senere akseptanseområder.

Kilder og styring: [valideringsstrategien](../plans/NOARK5-VALIDERINGSSTRATEGI.md), [faglig kontroll og rapportering](NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md), [eksisterende sjekklisteimplementasjon](../history/alpha/v0.2.1/NOARK5-DEPOT-CHECKLIST-V021-A15.md), [Noark-kildepolicy](../NOARK-SOURCE-LIBRARY.md), `AGENTS.md` og [utviklingsreglene](../DEVELOPMENT.md). Offentlig dokumentasjon skal være generell; reell leveransedokumentasjon, arkivskapers svar, personopplysninger og konkrete uttrekksevidenser oppbevares utenfor repositoryet i autorisert arbeids- og bevaringsmiljø.
