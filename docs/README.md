# Teknisk dokumentasjon – Data Workflow Manager

## DIAS / EPP (v0.3.3)

- [EPP SIP/AIC-pakkekontrakt](integrations/dias/EPP-SIP-AIC.md): primær
  KDRS/EPP-profil, selvstendige pakkejobber, XML/XSD, verifikasjon og
  åpne akseptansepunkter.
- [DIAS-metadata](integrations/dias/DIAS-METADATA-MAPPING.md): beholdt
  komplett 47-felt modell med profilspesifikk projeksjon.
- [Logging og proveniens](LOGGING-PROVENANCE.md) og
  [generisk hendelseslogg](reporting/GENERIC-LOG-EVENT-STORE.md): DWM-kontrakt,
  separat teknisk/depotlogg, bevaringsutvalg og sentral integrasjonsretning.
- [SWM-loggreferanse](integrations/dias/SIARD-PREMIS-LOGGING-REFERENCE.md):
  operasjonell logging og behandlings-PREMIS, konkrete observasjoner.

## Gjeldende status og navigasjon (2026-12-15)

- [Roadmap – aktiv milepælsplan](TODO-ROADMAP.md) – start her for neste inkrement.
- [Målbilder – produksjonslinje og faglig gjennomgang](design-reference/noark5/PRODUKSJONSLINJE-OG-FAGLIG-GJENNOMGANG.md) – revidert masterplan, akseptanse og gjenbruk.
- [Lokal datalagring og migrering](storage/USER-DATA.md) – samlet AppData-rot, profiler og konfliktbevaring.
- [Kodekart](CODE-MAP.md) – finn eksisterende funksjon, tjeneste og test før endring.
- [Etterkontroll og evidensavhengigheter](workflow/ETTERKONTROLL-OG-EVIDENSAVHENGIGHETER.md) – hva finnes, hva må klargjøres, gjenbruk og a10-plan.
- [Faglig valideringsarbeidsflate](quality/NOARK5-VALIDERINGSARBEIDSFLATE.md) – faktisk leveranse, praktiske observasjoner og åpne testpunkter.

Roadmap styrer rekkefølge; backlog styrer oppgaver; tekniske dokumenter
styrer kontrakter; arbeidsflatedokumentet beskriver faktisk status.
Oppdater disse ved endringer, ikke opprett konkurrerende planer.

Dette er dokumentasjonen for **utvikling, drift og teknisk oppbygning**. Enkle brukerveiledninger finnes i [GitHub Wiki](https://github.com/IKAMR/data-workflow-manager/wiki).

## Start her

- [Utviklingsregler](DEVELOPMENT.md) – arbeidsmetode, tester og delta-leveranser
- [Arkitektur](ARCHITECTURE.md) – programmets overordnede oppbygning
- [Grensesnitt og kontrakter](INTERFACE.md) – tekniske grensesnitt
- [CLI](CLI.md) – kommandolinjen
- [Testing](TESTING.md) – testprosedyre
- [Versjonshistorikk](RELEASES.md) – ferdige versjoner og releasenotater

## Videre utvikling – faglig validering fra v0.3.0

- [Valideringsstrategi for Noark 5](plans/NOARK5-VALIDERINGSSTRATEGI.md) – opprinnelig valideringsstrategi med revidert masterplan, ni objektnivåer, innholdsdekning, kontekst, periode, godkjenning og bevaring.
- [Depotets sjekkliste og leveransedokumentasjon](quality/DEPOT-SJEKKLISTE-OG-LEVERANSEDOKUMENTASJON.md) – gjennomgående sjekkliste, METS, arkivskapers dokumentasjon, vurderinger og rapportering.
- [Konsolidert backlog](plans/DWM-BACKLOG-CONSOLIDATED.md) – eksisterende funksjonskrav, tidligere planer, praktisk erfaring og gjenstående akseptanse.

De to nye fag-/plandokumentene beskriver den videre utviklingsretningen fra v0.3.0-a1, ikke funksjonalitet levert i v0.2.7. Ved motstrid om fremtidig valideringsflate og prioritering gjelder den nye strategien; tidligere krav, tekniske kontrakter og uferdige backlogpunkter er bevart. Dagens Enkel/Avansert kjøring beholdes. Konkret inkrement avklares før implementasjon.

- [Filformater og supplerende klassifisering](quality/NOARK5-KONTROLLNIVAER-OG-FILFORMATER.md) – PRONOM-evidens, lokale og felles definisjoner, manuell klassifisering og videre krav.
- [PUID-oversikt og kopihistorikk](quality/NOARK5-PUID-OVERSIKT-KOPIHISTORIKK.md) – filvalg, utkopiering, fremdrift og manifest.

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
