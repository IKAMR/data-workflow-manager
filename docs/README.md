# Teknisk dokumentasjon – Data Workflow Manager

Dette er dokumentasjonen for **utvikling, drift og teknisk oppbygning**. Enkle brukerveiledninger finnes i [GitHub Wiki](https://github.com/IKAMR/data-workflow-manager/wiki).

## Start her

- [Utviklingsregler](DEVELOPMENT.md) – arbeidsmetode, tester og delta-leveranser
- [Arkitektur](ARCHITECTURE.md) – programmets overordnede oppbygning
- [Grensesnitt og kontrakter](INTERFACE.md) – tekniske grensesnitt
- [CLI](CLI.md) – kommandolinjen
- [Testing](TESTING.md) – testprosedyre
- [Versjonshistorikk](RELEASES.md) – ferdige versjoner og releasenotater

## Emner

| Område | Innhold |
| --- | --- |
| [Noark 5-referanse](reference/noark5/) | Analyse, kontroller, krav og resultatmodeller |
| [Integrasjoner](integrations/README.md) | Arkade 5, Siegfried, DIAS og andre eksterne verktøy |
| [Arbeidsflyt](workflow/) | Jobber, jobblister, kjøring og kontrollpunkter |
| [Lagring](storage/) | Source, Work og lagringsstruktur |
| [Rapportering](reporting/) | Logger, resultater og rapportformater |
| [GUI](gui/) | Tekniske beskrivelser av brukergrensesnittet |
| [Detaljnavigasjon og innsyn](gui/DETALJNAVIGASJON-OG-INNSYN.md) | Felles mønster for radaktivering, detaljer, logg, resultater og kildeinnsyn |
| [Portabelt arkivinnsyn og bevaring](architecture/PORTABELT-INNSYN-OG-BEVARING.md) | Åpne bevarte og autoriserte lokale kopier direkte i DWM, søk, dokumentinnsyn og integritet |
| [Faglig kontroll og rapportering](quality/NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md) | Samlet arbeidsanalyse: Analyse og Resultatvisninger, felles begreper, Noark-nivå 1–9, U1/U2, faglige vurderinger og status, bobleindikator, DAKM, KS og bevaring |
| [Kvalitet og depotvurdering](NOARK5-DEPOT-PRESENTATION-AND-ASSESSMENT.md) | Faglige kontroller og vurdering |
| [Arkitektur](architecture) | Tekniske arkitektur- og ressursbeskrivelser |
| [Utvikling](development) | Utviklings- og oppsettsdetaljer |
| [Planer](plans) | Veikart og planer |
| [Løpende GUI-ToDo](plans/GUI-TODO.md) | Praktiske visnings- og navigasjonsforbedringer |
| [Historikk](history/README.md) | Eldre alpha-notater, delta-manifester og testnotater |

**Historikk er bevart, ikke slettet.** Gamle utviklingsnotater er flyttet ut av `docs/`-roten. Faste dokumenter og releasekontrakter beholder kjente stier der dette kreves av prosjektet.

For autoritative Noark-kilder, se [kildebiblioteket](NOARK-SOURCE-LIBRARY.md).
