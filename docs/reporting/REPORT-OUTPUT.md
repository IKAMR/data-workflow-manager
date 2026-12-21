# Rapport-output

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
