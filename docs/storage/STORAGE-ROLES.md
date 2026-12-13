# Lagringsroller per jobb

Dette dokumentet låser den første generiske mappekontrakten for Data Workflow Manager-retningen. Rollene beskriver **hva et område brukes til**, ikke hvilken fysisk mappestruktur et depot må ha. DIAS og andre pakkestrukturer beskrives i profil/setup/definition, ikke i de generiske rollenavnene.

## Source

- `source_root` – overordnet hovedområde for kildematerialet.
- `source_tar` – eventuell TAR-representasjon av leveransen.
- `source_unzipped` – eventuell utpakket representasjon av TAR-leveransen.
- `source_extraction` – mappe som inneholder det konkrete uttrekket det arbeides med.

`source_extraction` er valgfri. Eksisterende jobber bruker `source_root` som aktiv uttrekksmappe når `source_extraction` ikke er satt. Dette bevarer kompatibilitet mens source-modellen generaliseres.

DIAS er et pakkenivå og skal ikke bygges inn i disse feltnavnene. Innholdet kan blant annet være Noark 5, SIARD, ADDML-baserte uttrekk, JSON eller andre uttrekksformater.

## Arbeid

- `work_root` – hovedområde for arbeidet med jobben.
- `work_content` – valgfritt område for arbeidskopi/varianter av uttrekket.
- `work_operations` – område for validering, analyse, rapporter og andre operasjonsresultater.

Ingen av disse rollene krever bestemte fysiske mappenavn. Et depot kan eksempelvis mappe `work_operations` til `administrative_metadata/repository_operations`, mens et annet kan bruke en helt annen struktur.

XML/XSD-valideringen skriver fra a13 til `work_operations/xml-validation/`. Den skriver aldri rapporten til source som fallback.

## Arkiv

- `archive_root` – hovedområde for arkivpakke/AIP/AIC-finalisering.

Når DIAS brukes, er DIAS-strukturen under dette nivået standardstyrt. Det gjør ikke DIAS til en del av den generiske lagringskontrakten. Eksisterende `output_root` beholdes midlertidig som bakoverkompatibelt felt for dagens DIAS-kjøring og migreres ikke bredt i a13.

## DIP

DIP/innsynsområde låses ikke i a13. Aktuelle retninger omfatter blant annet SIARD/DBPTK for KDRS Søk & Vis, Noark 5-uttrekk og andre innsynsformater. Rollen konkretiseres når praktisk DIP-arbeid starter.

## Prinsipper

- Source behandles som read-only evidens.
- Generert analyse/validering går til eksplisitt arbeidsområde.
- Arbeidsområde og arkiv/finalisering er separate roller.
- Fysiske mappenavn og standardspesifikke strukturer tilhører setup/profil/definition.
- Roller skal kunne peke til lokal disk, ekstern disk, nettverksområde eller senere serverlagring uten å endre operasjonssemantikken.

## Praktisk presisering i a14

Source-panelet velger den konkrete **Source – uttrekksmappe**. Etter at `source_root` settes til en overordnet felles Source – hovedmappe skal aktiv jobb derfor fortsatt identifiseres mot `source_extraction`, ikke mot `source_root`. Dette er særlig viktig når mange jobber deler samme mottatte hovedområde.

Den overordnede kjøreloggen beholdes sentralt i applikasjonens konfigurerte loggområde. Som standard speiles samme logg samtidig til:

`<Arbeid – operasjoner>/workflow_logs/`

Dette styres av setup-verdien `copy_run_log_to_work_operations` (standard `true`). PREMIS er et separat provenienslag og erstatter ikke vanlig workflow-/kjørelogg.

## Jobblister: sentral eller prosjektlokal master

En jobbliste har alltid én autoritativ `.n5jobs`-fil. Workflow Manager skal ikke holde to redigerbare masterkopier synkronisert.

GUI støtter to arbeidsmåter:

- sentral jobbliste i appens konfigurerte standardmappe (`job_list_dir`)
- prosjektlokal jobbliste direkte under `<Arbeid – operasjoner>/wf`

`wf` er bevisst generisk og skal ikke hete `n5wf`; samme orkestreringsstruktur skal kunne brukes for Noark 5, SIARD og andre profiler senere. Workflow Managers egne prosjektlokale kjørelogger hører hjemme under `wf/logs`. Faglige testresultater (for eksempel Noark 5-kontroller eller Arkade 5-resultater) skal ikke tvinges inn under `wf`.

Appen husker inntil ti sist brukte jobblistemapper i tillegg til standardmappen. Åpne/Lagre som lar brukeren velge standard, prosjektlokal `wf`, et nylig brukt sted eller en annen mappe. Valg av et nylig sted endrer ikke den konfigurerte standardmappen.


## Prosjektlokal Workflow Manager-struktur

Når en arbeidsmappe representerer ett prosjekt med én autoritativ jobbliste, brukes:

```text
<Arbeid – operasjoner>/
└── wf/
    ├── <prosjekt>.n5jobs
    ├── project.json
    └── logs/
```

`project.json` er et prosjektmetadata-/preferanselag, ikke en kopi av jobben. Jobbtilstand,
workflow, operation parameters og lagringsroller ligger fortsatt autoritativt i `.n5jobs`.

Første format av `project.json` lagrer:

- `project_name`
- `profile_id`
- `job_profile_id` (valgfri referanse, reservert for senere sentrale jobbprofiler)
- `job_list_file`
- et begrenset `settings`-objekt for prosjektlokale preferanser
- opprettet/endret-tidspunkt

I a14 brukes prosjektinnstillingen `copy_run_log_to_work_operations`. Globale UI- og
applikasjonsinnstillinger forblir sentrale og kopieres ikke inn i prosjektet.


## Åpning og historikk for jobblister

Åpning og lagring har ulik brukerflyt:

- **Åpne:** kjente prosjekt-/historikkfiler vises med fullt filnavn og kan åpnes direkte.
  Historikkposten kan slettes uten at `.n5jobs`-filen på disk slettes.
- **Lagre som:** brukeren velger først standard, prosjektlokal eller nylig brukt mappe,
  og velger deretter filnavn i ordinær Lagre som-dialog.

Historikken omfatter både nylig brukte mapper og nylig brukte `.n5jobs`-filer.
Dialogen dimensjoneres etter de lengste viste stiene innenfor tilgjengelig skjermbredde.


## Diskregister og portabilitet (v0.3.0-a24)

Lokalt register i brukerens runtime-data `volume-registry.sqlite`,
uavhengig av Source, Work og autoritativ jobbliste. Ingen automatisk
rekursiv skanning ved oppstart. Bruk Eksisterende jobber → Diskregister.

- Volum: Windows klient+volum-GUID, logisk UNC-endepunkt for nettverk,
  serienummer, label, filsystem, kapasitet/ledig plass, status og aktuell
  mapping. På annen klient er serienummer/filsystem bare en kandidat;
  eksplisitt fysisk bekreftelse kreves. Ingen stasjonsbokstav som
  identitetsnøkkel. Ukjente volumer kan undersøkes men ikke knyttes til
  leveranser. Frakoblet/ukoblet vises separat fra tilgjengelig.
- Leveranse: eksplisitt registrert mappe relativt til volumroten, unik ID.
  Ingen automatisk gjenoppretting av jobb eller endring av historiske stier.
  A14s verifiserte alias og hent Work-jobb brukes ved behov.
- Inventar: eksplisitt avgrenset rekursiv metadataundersøkelse; valgfri
  SHA-256. Lenker/reparse-punkter og andre volum utelates med feiltekst;
  avbrutt inventar rulles tilbake, ferdig inventar beholdes historisk.
  Fildetaljer sidevis. Metadata-/hashinventar er ikke attest for hele
  leveransen eller en Noark-kontroll.
- Katalogutveksling: JSON `dwm.volume-catalog`, versjon 1, med volum-
  og leveranse-ID-er og relative stier. Ingen lokale mappings, filinventar,
  originalfiler eller Work-data i eksporten. Import er eksplisitt,
  avviser identitets-/leveransekonflikt i én transaksjon. Eksport lagres
  med unikt navn i registerets runtime-mappe; del kun autorisert.
- Native Windows-volumoppslag, F/G, offline/nettverk, fysisk bekreftelse,
  gjenåpning av Work på ny klient og store inventarer må prøves praktisk.
  Ingen automatisk omskriving av Work eller gjeldende jobbliste.


## Fysisk arbeidsområde og overføringsrolle (v0.3.0-a25)

Fysisk depotarbeidsområde er ikke den avledede DWM Work-mappen.
A25 registrerer eksisterende fysisk mappe med lokal identitet,
rolle og valgt lagringsprofil uten å kopiere eller godkjenne den.
Profil-ID er referanse til den eksisterende profilkatalogen, ikke
automatisk materialisering av en ny DIAS-/AIP-struktur. Jobbens
lagringsroller endres ikke.

Formål: arbeidskopi, sikkerhetskopi, karantene, kandidat til bevaringskopi
(ikke endelig bevaringsgodkjenning). Ny overføring oppretter unik mappe
under eksplisitt valgt, eksisterende målforelder:

```text
DWM-overforing-<uuid>/
    transfer.json
    payload/                 (kopiert innhold i relativ struktur)
    .pending/                (private mellomfiler, ikke verifiserte kopier)
    evidence/
        manifest.jsonl
        attempt-<uuid>/       (kopilogg, sammendrag, PREMIS, evt. Robocopy-logg)
```

Lokalt runtime-register og planmappe (se CUSTOM-WORK-AREA.md) beholdes
også dersom mål forsvinner. Arbeidskopi/status betyr ikke juridisk/faglig
godkjenning, sikret backup, antivirus eller ferdig bevaringspakke.

### a26 – profilbasert forslag og foreløpig Work-registrering

IKAMR-profilen aksepterer også Source under `content/_work`. Foreslå
`work_operations/<app-undermappe>/aNN` basert på valgt profil og faktiske
mappenavn, uten automatisk opprettelse eller helinventar. Neste ledige
nummer er et forslag, ikke en reservasjon. Opprettelse er eksplisitt og
skal feile ved konflikt. Individuelt valgt Work kan fortsatt benyttes.

Ved ny, direkte valgt, tom Work kan DWM før metadataimport lagre
`dwm-registration-v1.json`: identitet for Source og Work og sti/SHA-256
for original kilde-XML. Ved gjenbruk kreves samme identiteter, samme
original og uendrede kopier; bare foreløpig registreringsinnhold tillates.
En eldre mappe som kun inneholder kopiert kildeevidens uten slik binding
klassifiseres som uverifisert, ikke tom. Velg annen Work; ikke slett den
gamle. Eksisterende jobbstatus, resultater og manifest overskrives ikke
av ny registrering. Flytting som endrer fysisk identitet krever egen
eksplisitt identitetsavklaring. Markøren erstatter ikke kanonisk job.json.


### Profilbasert flerjobbsøk

Batch-søk gjenbruker profilens Source-prefiks/alternativer, herunder
IKAMR content/_work, og profilens work_operations-rolle. Dokumentmapper
og kjente Work-/repository_operations-mapper gjennomgås ikke som Source.
Valg av Work må ligge under det tilhørende arbeidsområdet og aldri
overlappe Source. Gjenbruk av eksisterende Work krever samme registrerte
Source, UID og kompatibel jobbstatus; remapping til annen klient gjøres
eksplisitt via eksisterende remap-funksjoner først.

## Enkel – steg 2, «Finn Work-forslag» (v0.3.0-a28)

Profilvelgeren viser effektiv standard fra Setup. Velg en annen profil
for aktuell Source for å søke på nytt, eller bruk «Finn Work-forslag»
etter at tilgangen til en disk er gjenopprettet. Bytte av Source
nullstiller profilvalget til Setup. Søk og profilbytte oppretter ingen mapper,
endrer ikke Setup og erstatter ikke et manuelt Work-valg.

For et uttrekk i `content/_work/<uttrekk>` eller `content/sip/content`:
velg «Pakkeorientert – felles pakkerot». Med standard app-undermappe
undersøkes `repository_operations/dwm` under samme pakkerot. Kontroller
hele stien før «Bruk valgte forslag». Et profiltreff er ikke en godkjenning
av eksisterende Work. Uten passende profil kan Work velges manuelt utenfor Source.

## Valgt Work og påbegynt registrering (v0.3.0-a29)

Finn Work-forslag beholder markeringen av den aktuelle Work-stien.
En aktiv godkjent nyregistrering med samsvarende Source/Work og jobb i
minnet vises separat fra uverifisert historisk Work. Dette er visning,
ikke gjenbrukstillatelse. Nye aNN forblir alternative forslag.

Ved eksplisitt gjenåpnet lagret utkast kan DWM verifisere et foreløpig
Work-område med registreringsbevis, fysisk Source-/Work-identitet og
kildemetadataens SHA-256. Kun forventet registreringsinnhold (metadata,
evidensmanifest, arbeids-XML, eventuelle jobblistefiler) tillates.
Manifest og bevart kildekopi må samsvare med registreringen. En annen
Source, ukjent historikk, fremmed Work-ID eller manglende bevis skal ikke
adopteres automatisk. Eksisterende kanonisk Work kontrolleres mot UID.
Den ordinære Work-/preflight-kontrollen og originaldataenes vern beholdes.

Revisjon a29-r02: ved gjenåpning av lagret metadatautkast må manifestets
og metadataregisterets absolutte originalsti fortsatt løses til samme
originalfil som registreringsbeviset. Windows kort-/langsti alene er
ikke avvik. Fysisk Source-/Work-identitet og SHA-256 er uendret.
