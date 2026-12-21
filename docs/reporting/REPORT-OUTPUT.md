# Rapport-output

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
