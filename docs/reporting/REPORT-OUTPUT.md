# Rapport-output

## v0.3.2-a7 – endelig mottakerinventar og lesbarhet

A23 fryser ferdige HTML-, A–D-, PDF- og DOCX-filer før de interne
A51-delingsoversiktene revideres. Delingsoversikten inneholder bare eksakt
mottakerallowlist, inkludert alle detalj-/fagregistersider. Den felles
manifestfilen, index, andre mottakerfiler, rapportgrunnlag og guider inngår
ikke i handoff-listen. A23 verifiserer både endelig manifest og semantisk
mottakerinventar ved forhåndsvisning og eksport; ingen automatisk deling.
A32 oppdaterer også sine guider etter faglig kontekst. Handoff-oversikten
er en lokal inventaroversikt, ikke en ny selvstendig pakke eller anonymisering.

HTML har navigasjon, seksjonsankere og tilgjengelige dokumentformater;
internt index viser begge mottakere og kontrollgrunnlag. Kort header,
middels (system-/arkiveieridentitet) og full (inkl. eksakt rapport- og
katalogbinding) endrer bare presentasjon. Systemprofil lagrer eksplisitt
generell beskrivelse/navn/leverandør lokalt; lokal historikk lagres ikke
i profilen. Eldre tekstprofiler krever særskilt gjennomgang. Felt er
oppgitte opplysninger, ikke ny kanonisk metadata.

PDF/Word har stående hoveddel og liggende vedlegg med sideskift; brede
arkivdeltabeller i hoveddelen deles med identifiserende kolonne gjentatt.
Rapport-ID og sidetall i bunntekst. PDF har faktiske TOC-sidetall;
Word beholder native TOC-felt og redigerbare diagrammer. Faktisk Word-
paginering avhenger av renderer og redigering; oppdater F9, ikke beregn
fiktive sidetall. E er fortsatt valgfritt PDF-vedlegg. Ingen nye avhengigheter.
Native Windows/Word og full test.bat er åpen.

## v0.3.2-a6 – RAP-01–12

Begge mottakerløp bruker felles presentasjon og rapport-ID (målmappens navn),
genereringstidspunkt, DWM-versjon og rapportrevisjon. Identitet fryses i manifest.
HTML har ett samlet navigasjonsfelt. PDF har TOC foran faginnholdet og
årsdiagram med fargeforklaring; Word har native redigerbare diagrammer med
innebygde XLSX-data, vektede kolonner og felt for innholdsfortegnelse (F9).
PDF E viser alle kildeposter med G-referanse til fellesmerknad; individuelle merknader
beholdes. Ingen kildeposter fjernes eller omklassifiseres.

Fysisk dokumentinventar er bare et tidligere verifisert A210/Siegfried-omfang,
ikke en ny opptelling. Valgt PRONOM-profil viser komplette observerte PUID-grupper
separat, også aksepterte grupper, med hash og observasjonstall. Manglende grunnlag
markeres. Jobbnavn og rapportert/observert periode vises separat fra vurderingen.

Systembeskrivelsen kan hentes/huskes eksplisitt under selvvalgt lokal systemprofil.
Beskrivelsen er ikke kanonisk metadata; den kopieres til utkastet etter brukerens valg.
Ikke lagre sensitive opplysninger i lokale gjenbruksprofiler.
Native Windows-akseptanse gjenstår.

## v0.3.2-a5 – begge mottakere

Hovedrapporten viser mottaker/avsender, systemidentitet, valgfri
systembeskrivelse for rapportutkastet, valgt uttrekksvurdering og
eventuelt konfliktvarsel før kontrollstatistikk. Vedlegg A–D er separate
mottakerfiler, lenket øverst i ny fane. Faglige valg og underliggende
kildeposter står separat; ingen ny kontroll. Vedlegg C viser inntil 100 valgte
individuelle funnvurderinger med eksplisitt totaltall; det komplette registeret
følger alltid pakken. HTML-forhåndsvisning og
rapportfiler fryses før eksplisitt eksport.

PDF har bokmerker, klikkbar innholdsfortegnelse, sidetall og løpende
sideflyt. Valgfritt E viser alle tekniske kildeposter kompakt, ellers
følger komplett HTML/CSV/JSONL-register separat. Vedlegg E har en eksplisitt kapasitetsgrense på 10 000 kildeposter / 32 MiB råregister; over grensen avvises utkastet uten avkorting, og komplett separat register er alternativet. Word har klikkbare relative lenker til følgefilene, redigerbare
tabeller, gjentatte tabellhoder, sidetall, native TOC-felt som oppdateres
i Word og dokumentmetadata. Hovedbegrunnelsen gjentas ikke i dokumentet;
tekniske kildebelegg beholdes. Aktive PDF/Word bruker eksisterende lxml
og reportlab/python-docx; eldre eksport med BeautifulSoup er uendret.
Windows-visning, utskrift og full test.bat inngår i praktisk akseptanse.

## v0.3.2-a4 – mottakerrapport

HTML-hovedrapporten har vedlegg A–D øverst, åpnet i ny fane, valgt
uttrekksvurdering før kontrollstatistikk og fellesmerknader med kildeproveniens.
Vedlegg C viser tekniske kildeposter per kontroll, ikke unike objekter.
Valgfrie samlede PDF og DOCX inneholder hovedrapport og tilgjengelige vedlegg
samt valgt fagregister, med sideskift; komplette detaljer og CSV/JSONL
beholdes separat. Word benytter tabeller, ikke HTML-diagrammer.
PDF krever reportlab og BeautifulSoup; DOCX krever python-docx og BeautifulSoup.
Filene genereres før manifest og verifisering, og eksporten kopierer nøyaktig
forhåndsvisningspakken. Ingen automatisk sending. Native PDF-visning må testes
på Windows; Word åpnes eksternt etter eksplisitt valg.

A15 etablerer en felles retning for rapport-output i Data Workflow Manager.

## Bruk

Arkade 5-analysen kan eksporteres direkte fra analysevinduet med
`Generer rapport...`.

Fra `Resultatvisninger -> Ekstern evidens` kan alle importerte Arkade 5-
analyser eksporteres samlet med `Generer alle rapporter...`.

Brukeren velger output-mappe. Sist brukte rapportmappe huskes som
`last_report_output_dir`, slik at neste eksport starter samme sted.

## Formater i a15

Hver Arkade 5-analyse genererer:

- HTML: selvstendig, lesbar rapport for praktisk bruk og utskrift.
- JSON: strukturert sidecar med samme analysegrunnlag og proveniens.

Rapportnavnet inneholder Arkade testdato og import-ID.

## Videre retning

Rapport-output er lagt i `noark5_workflow/reporting/` slik at andre DWM-
rapporter senere kan bruke samme output-mekanisme. Målet er at brukeren skal
kunne velge ønskede rapporttyper og generere dem samlet til én valgt output-
mappe, uten å lete etter resultatfiler i Work-strukturen.
