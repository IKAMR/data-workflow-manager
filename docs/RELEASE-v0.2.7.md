# Data Workflow Manager v0.2.7

## Faglig kontroll, innsyn, dokumentindeksering og robust flerjobbkjøring

Endringer siden **v0.2.6** (utviklingsløp v0.2.7-a1–a64):

- **Analyse og Noark 5-innhold:** Arkivdel- og årsnavigasjon, lesbare verdifordelinger, objektnivå 1–9, individuelle analyser og U1/U2-dekningskart. Kildebundet sidevis objektinnsyn for de åtte strukturelle XML-nivåene, med relevante metadata, hierarki og filreferanser; fysisk fil/PUID som eget niende nivå. Flerjobbanalyse, arkivdel- og periodeoversikter og metadatareferanser med dokumentert Noark-versjon og M-ID. Strømmende behandling av U1 og flere XPath-analyser, samt regresjonsrettelser for større XML-grunnlag.
- **Filformat og dokumentavstemming:** Sorterbare PUID-, kategori- og MIME-oversikter, formatprofil, faglige vurderinger og sikker dokumentkopiering. Siegfried er avgrenset til entydig dokumentmappe med underkataloger; avstemming skiller dokumentobjekter, unike filreferanser, gjentatte referanser og fysisk filinventar. Historiske Arkade-/Siegfried-kilder og formatvurderinger beholdes separat.
- **Faglig kvalitetssikring og rapportering:** Kildebundne objekt-, metadata-, verdigruppe- og samlingsvurderinger, merknadsindikatorer, DAKM-kunnskapsbase og gjenbruk av standardtekster. Samlet faglig status, tydeligere rapportmottakere, rapportutkast og separate faglige registre i HTML/CSV/JSONL med proveniens og rapportmanifest. Eksisterende periode-/depotvurderinger, sjekkliste og klassiske Resultatvisninger beholdes. Ingen automatisk faglig statusarv eller godkjenning.
- **Evidens og etterkontroll:** Styrket identitets- og revisjonsbinding mellom A140, A210–A260 og lagrede rapporter; verifisert gjenbruk der samme kilde og omfang er dokumentert. Historisk fullført kjøring skilles fra gjenstående etterkontroll. Eksplisitt fortsettelse, avviksstatus, sperre mot utilsiktet omkjøring og robust håndtering av delvis evidens og Windows-fillåser.
- **Søk og innsyn:** Felles kildebevisst søk i arkivstruktur, løpende/offentlig journal, endringslogg og støttet dokumentinnhold. Sidevis treff med arkivkontekst, objekt-/metadataindekser, skrivebeskyttet filviser og verifisert dokumentinnsyn der støttet. Pilot for portabelt innsyn i eksplisitt valgt bevart kopi, uten ny kontroll eller skriving i bevart Work.
- **Valgfri indeksering A270/A280:** Metadata og dokumentfulltekst kan planlegges i ordinær arbeidsflyt eller klargjøres som etterarbeid. SQLite-baserte indekser, avgrenset lokal ekstraksjon for støttede formater, avbrudd/fortsettelse, delvis søk, deknings- og utelatelsesstatus. Felles kjøreplanlegger for ett eller flere uttrekk, ressursanslag og tidlig inventering med eksplisitt startvalg. Ingen OCR i denne versjonen.
- **Enkel og Avansert modus:** Forbedret flerjobbimport, jobb- og profilvalg, statusavhengig navigasjon, komprimert layout, uavhengig merking i Avansert, lagrede visningsvalg, kjøredetaljer og målbart fremdriftsgrunnlag. Kjøremeldinger/livstegn skilles fra faktisk økning i behandlet mengde; A270/A280 viser kjente tellere, ukjent total, øktbasert tidsanslag og dokumenterte milepæler. Beholdt eksisterende arbeidsflyt, Source/Work og kontrollpunkter.

De enkelte utviklingstrinnene og akseptansestatusen fremgår av [CHANGELOG](../CHANGELOG.md), [konsolidert backlog](plans/DWM-BACKLOG-CONSOLIDATED.md), [GUI-ToDo](plans/GUI-TODO.md) og de relevante fag-/arkitekturdokumentene.

## Kompatibilitet og faglige avgrensninger

- Eksisterende `.n5jobs`, Source/Work, resultater, jobbhistorikk og vurderinger videreføres. Ordinær navigasjon skal ikke kreve omkjøring av ferdige jobber. A270/A280 er valgfrie; ferdig teknisk kjøring, komplett indeksbehandling og faglig godkjenning er forskjellige tilstander.
- Noark 5 v3.1, 4.0 og 5.0 holdes adskilt i kildegrunnlaget. XSD-validering, historiske XPath-/KDRS-resultater, standardverdier, avleveringsregler og faglig vurdering er ikke det samme. Full normativ M-ID-/kravdekning, full U1/U2-underberegningsparitet og komplett innholdsvalidering er ikke verifisert.
- Identifisert filformat er ikke bevis på formatkonformitet eller lesbarhet. Fulltekst gjelder støttede formater og faktisk ekstraherbar tekst; krypterte, ikke støttede, tekstløse eller feilede dokumenter kan være utelatt. Full PDF/A-konformitet, OCR og portabel dokumentfulltekst er ikke dokumentert som ferdige leveranser.
- Faglige merknader, kontrollfunn og sjekklistebesvarelser kan ligge i separate registre og visninger. Full tverrvisningsparitet, samordning av overlappende funn, komplette innholdsvedlegg per arkivdel, faktisk rapportforhåndsvisning for alle valgte vurderinger, mottakerisolasjon og formell AIP-finalisering gjenstår.

## Kjent praktisk feil og verifiseringsstatus

**Åpen P0-feil fra a64:** Felles detaljviser kan ikke lukkes i det dokumenterte Windows-forløpet Kvalitetssikring → Alle tester → `kdrs.c13` → Detaljer (`master-results.json`). Lukk/X kan utløse `TypeError` i Qt-dialogens `reject()`/`done()`-livsløp og blokkere videre gjennomgang. Feilen er ikke rettet av dokumentasjons- eller versjonsoppdateringen. Det er ikke verifisert om alle øvrige detaljruter er rammet eller om prosessen avsluttes. Se [backlog punkt 32](plans/DWM-BACKLOG-CONSOLIDATED.md#63-blokkerende-lukkefeil-32--praktisk-gjennomgang-stoppet) for reproduksjon og akseptanse. Rett og retest før videre faglig akseptanse som avhenger av detaljviseren. Ikke omtal GUI-akseptansen som fullført.

Verifisert pushet grunnlag: `dev-0.2.7-alpha`, commit `e538afcb5ab01fb44bef762d6c52a9b459413394`. Den committede [a64-testloggen](test-results/v0.2.7-a64.md) fra 2026-12-06 rapporterer 5 794 kjørt, 5 734 bestått, 0 feil, 0 feil under kjøring og 60 hoppet over. Det er teststatus for **a64**, ikke for sluttversjonen. Praktisk akseptanse av hele valideringsløpet er ikke fullført, og automatiserte tester fanger ikke nødvendigvis den dokumenterte lukkefeilen.

## Releasekontroll før commit, tag og publisering

1. Start fra avtalt pushet a64-baseline. Bevar alle eksisterende endringer og historikk. Den nye valideringsstrategien og sjekklistedokumentasjonen er planer, ikke nye GUI-funksjoner i denne releasen.
2. Kjør full `test.bat` på siste alpha og kontroller den kjente praktiske lukkefeilen. Avklar eksplisitt med releaseansvarlig om publisering skal utsettes for retting. En eventuell publisering med kjent begrensning må ikke presenteres som fullstendig praktisk godkjent.
3. Klargjør konsistent `version.py` og `pyproject.toml` til `0.2.7`, med nøyaktig én v0.2.7-oppføring i [versjonshistorikken](RELEASES.md). Kjør `py tools/release_gate.py`, `py tools/release_prepare.py --check` og `py tools/docs_layout.py --check`; alle må bestå.
4. Kjør full `test.bat` på Windows med sluttversjonen. Kontroller `docs/test-results/v0.2.7.md` og null feil. Praktisk prøve via `start.bat`, med eksisterende jobbliste, ordinær kjøring/fortsettelse, indekser og tilgjengelige faglige arbeidsflater. Bevar Source/Work og vurderingshistorikk. Ikke omgå sperrer eller koble ut tester.
5. Releaseansvarlig foretar commit, push, tag og publisering først etter verifisering og eksplisitt beslutning om gjenstående begrensninger.

## Videre utvikling – v0.3.0

Dagens Enkel/Avansert modus for teknisk kjøring beholdes. Fra v0.3.0-a1 skal utviklingsløpet ta utgangspunkt i en ny, sammenhengende faglig valideringsflate for elarkivaren: fast tab-basert hovedvindu, ni Noark 5-nivåer, helhetlig gjennomgang av innhold og sammenheng, senere periodevurdering, sjekkliste, godkjenning og bevaring. Gjenbruk eksisterende analyser, indekser, vurderinger og rapporttjenester. Avklar hvert inkrement før implementasjon.

- [Ny valideringsstrategi – GUI og funksjon](plans/NOARK5-VALIDERINGSSTRATEGI.md)
- [Depotets sjekkliste og leveransedokumentasjon](quality/DEPOT-SJEKKLISTE-OG-LEVERANSEDOKUMENTASJON.md)

Tidligere utviklingsplaner er ikke bindende rekkefølge; krav, historikk og uferdige oppgaver beholdes. Disse to plandokumentene er del av release-dokumentasjonen som fremtidig mål, ikke levert ny funksjonalitet.
