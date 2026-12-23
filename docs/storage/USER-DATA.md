# DWM – lokal datalagring og migrering (v0.3.2-a13)

## a28 – leveransekontekst per Work

`metadata/report_delivery_relations.json` i valgt DWM Work er en
jobbspesifikk registrering (schema 1), ikke en delt profil. Eksplisitt
lagring med validering, midlertidig fil og atomisk publisering; forventet
innhold kontrolleres før erstatning. Binding er Work-UID og
depotgrunnlagets SHA-256. Ved ny kontrollrevisjon vises eldre kontekst
kun for ny eksplisitt gjennomgang/lagring. Kontekst fra annen jobb,
ugyldig fil eller lenke avvises. Ingen automatisk skanning/skriving ved
åpning. Rapportmanifest fryser den valgte registreringen; tidligere
eksporterte rapporter endres ikke. Samtidig flerskriverstøtte og
serverbasert register inngår ikke i denne leveransen.

## a27 – rapportoppsett i eksisterende profiler

Ingen ny datarot/nytt profilregister. Depotvarianten kan ha valgfritt
layoutfelt (order, texts og template). Egen portabel rapportprofil kan
ha valgfritt variantfelt med hele den effektive depotvariantens valg.
Eldre profilfiler uten disse feltene beholder samme bytes og oppførsel.
Tekstbinding lagrer kun ID, revisjon og SHA-256, ikke en kopi av lokal
ressursfil; importer/eksporter den eksakte ressursen separat på ny
klient. Manglende revisjon gir ingen fallback til siste. Jobbspesifikt
endret oppsett lagres kun ved eksplisitt lagring; den ferdige rapportens
manifest fryser oppsett og avtrykk.

## a26 – regelstyrt ressurs og frosset forslag

Samme register, portable konvolutt og filnavn. En ny revisjon kan ha
valgfritt `data.rule` med field, operator og value; eldre ressurser
uten regel beholder identiske bytes/avtrykk og krever ingen migrering.
Nye regler skal lagres som ny revisjon, aldri som overstyring.
Felt-/regelutfylling og manuell redigering av et forslag er per rapport,
ikke oppdatering av den gjenbrukbare ressursen. Inkludert forslag,
kildeverdier og bekreftet tekst ligger kun i den private/verifiserte
rapportpakken, ikke i en ny sentral database. Utelatt forslag lagres
uten tekst eller feltverdier. Se REPORT-OUTPUT for manifestkontrakten.

## a25 – lokale rapporttekstressurser

`report-texts/<32 hex ressurs-ID>-r<6 siffer revisjon>.json` under
eksisterende per-bruker DWM-datarot. Bruk samme portable profilkonvolutt
`dwm.portable-profile`, versjon 1, kind `report-text`.
`data`: resource_id, revision, language (nb-NO/nn-NO/en), category
(standard/system/depot/letter), module (R01–R22), owner, body, fields.
Tekst 1–5000 tegn; 5000 revisjoner per register, maks 12 valgte.
Eier er en ressursopplysning, ikke autentisering.

Lagring er atomisk uten overskriving av eksisterende ID/revisjon.
Identisk import er idempotent; konflikt avvises. Ny revisjon fra
siste eksisterende revisjon får samme ID og neste revisjonsnummer.
Ingen automatisk sletting eller omskriving av historikk. Registeret
er ikke Work-evidens eller en ny system-/depotprofil. Individuell
portabel import/eksport gir organisasjonsgjenbruk; sentral server og
felles kuratert distribusjon er senere arbeid. Ikke lagre lokal
systemhistorikk eller saks-/personopplysninger som gjenbrukbar
standardtekst. Manifestet fryser valgt konkret tekst/revisjon;
ingen live lenke til registeret i publisert rapport.

## a23 – lokal oppryddingsjournal

`report_operations/cleanup/<sha256>.json` under brukerens lokale
DWM-datarot registrerer eksakt forlatt privat rapportmappe og fysisk
identitet. Journalen er ikke rapportinnhold eller Work-evidens og
skal ikke eksporteres. Bare kjente private mapper ryddes, med ny
identitets- og lenkekontroll. Ingen bred skanning; erstattet mappe
beholdes. Ferdig journal slettes; låste rester forsøkes på nytt
automatisk, også ved senere oppstart. Hvis journalen ikke kan
skrives, forsøkes rydding i samme prosess og loggen varsler om det.

## a22 – obligatorisk registrering ved oppstart

Etter migrering av eksisterende brukers data, før Qt oppretter API,
runtime-identitet, hovedvindu eller åpner jobbliste, kreves en lagret
profil med alle fem felt. Komplett profil åpner direkte; første start
eller manglende organisasjonsfelt åpner samme editor som Setup.
Avbryt avslutter DWM uten å åpne arbeidsflaten. Lagring verifiseres
ved ny lesing; eldre profil-ID bevares. Delvis organisasjonsprofil
kan kompletteres; ugyldig/uleselig eksisterende fil stoppes for
gjenoppretting, ikke automatisk erstatning. Profillagring bruker
eksisterende atomiske JSON-skriver. Ingen krav til GUI-registrering i CLI.

Hver Windows-konto beholder sin per-user rot og lokale Setup.
Senere: flere DWM-identiteter i samme klientrot, med eksplisitt aktiv
identitet og stabile ID-er; serverautentisering og autorisasjon følger
klient/server-planen. Lokal profil er registrert identitet, ikke en
autentiseringsmekanisme. Historisk identitet må ikke omskrives.

## a21 – utvidet brukerprofil

Samme `user-profile.json` (formatversjon 1) utvides additivt med
`organization` og `organization_short_name`. Eksisterende profil og
bruker-ID beholdes; tidligere profiler uten feltene leses fortsatt.
Ny/redigert GUI-profil skal ha navn, brukernavn, e-post, organisasjon og
kortnavn. Før ny GUI-rapport må profilen kompletteres. Eldre
historisk forfatteridentitet omskrives ikke. Personverdier skal aldri
hardkodes i repo, test eller delta. Setup og rapportdialog åpner samme
lokale editor. QSettings lagrer systemkoblingen per Work-UID/system,
steg 6/7-størrelser og infoorientering i steg 7; ikke i leveransen.

## Aktiv rot

Windows: `%LOCALAPPDATA%\IKAMR\DataWorkflowManager`.
Andre systemer: `$XDG_DATA_HOME/IKAMR/DataWorkflowManager` (fallback
`~/.local/share/IKAMR/DataWorkflowManager`).
Setup – Generelt – Datamappe viser stien og åpner den i filbehandling.

| Innhold | Relativ plassering |
| --- | --- |
| Brukeridentitet | user-profile.json |
| Depotprofiler, rapportvarianter, bred og kompakt logo | depot-profiles.json, depot-profile-assets/ |
| Eldre lokale rapportprofiler | report-profiles/ |
| Systemprofiler, lokal GUI-status, arbeidsflate, profilvalg og historikk i QSettings | qt/IKAMR/*.ini |
| Globale innstillinger | config.json |
| Metadata-/standardtekstmaler | metadata_templates.json |
| Lokale erfaringsmerknader | noark5/experience/local_practice.json |
| Eksternt verktøyregister | external-tools-v1.json |
| Lokale logger og indeksobservasjoner | diagnostics/ |
| Lokal rapportgjenoppretting | report_operations/ |
| Volumregister og fysiske overføringer | volume-registry.sqlite, physical-transfers/ |
| Migreringsjournal og originaler | _migration/ |

Denne mappen er ikke Source, Work, jobblistemappe, installasjonsmappe,
eksternt verktøyområde eller depotets autoritative ressursbase.
Eksplisitte brukerangitte utdata-/loggstier endres ikke. Installert program og
install-state.json under Programs, SIARDManager/Siegfried, DAKM osv. er ikke
DWM-brukerdata og flyttes ikke.

## Migrering ved første oppstart

Lukk alle DWM-instanser, også eldre versjoner, før oppdatering. Kjente
Windows-kilder: IKAMR/Noark5WorkflowManager, IKAMR/DWM og uregistrert
DataWorkflowManager i Local samt tilsvarende kjente Roaming-kilder. Eksisterende
kanonisk rot gjenbrukes. Andre plattformer har tilsvarende eldre, eksplisitte
stier i kodekartet. QSettings med organisasjonen IKAMR og applikasjonsnavnene
DWM-Qt, Data Workflow Manager og DataWorkflowManager (samt organisasjonsnivå)
migreres fra NativeFormat og IniFormat før ordinære GUI-objekter opprettes.

1. Registrer pending-transaksjon under `_migration/legacy`.
2. Inventer ordinære filer, avvis lenker/reparse-punkter og spesialfiler.
3. Flytt den gamle mappen atomisk til transaksjonens `source/` på samme
   volum. Dette er den originale mappen, ikke en sletting.
4. Kopier manglende filer med SHA-256-verifikasjon. Ved konflikt beholdes
   motparten i `previous/` før sammenslåing eller annen endring.
5. Verifiser originalene og skriv manifest med filnavn, avtrykk og resultat.
   Ved avbrudd gjenopptas pending-transaksjonen, ikke en ny blind kopiering.
   Ferdig transaksjon kjøres ikke om igjen; slettede profiler gjeninnføres ikke.
6. Repo-lokal config.json kopieres én gang per absolutt lagringssti, men
   originalen beholdes der som inaktiv gammel fil.
7. Qt-verdier sikres i `_migration/qt` før INI-migrering; registry-verdiene
   slettes ikke. Med ferdig journal leses ikke eldre Qt-innstillinger igjen.

Ikke flytt/slett sikkerhetskopiene før det er kontrollert at alt ønsket
innhold er tilgjengelig. Backup kan inneholde interne logger, persondata og
lokale stier; ikke legg den i Git, rapportpakke eller del den ukritisk.

## Konfliktregler

- Identiske filer: ingen ny aktiv kopi nødvendig.
- Ulike navn/ID: bevares begge i aktivt register. Depotprofiler med samme ID
  men forskjellig innhold får deterministisk kopiert ID og merket navn;
  rapportprofiler og navngitte systemprofiler får «(migrert …)»-navn.
  Systemprofiler uten søkeindeks beholdes med eksisterende hash-nøkkel;
  ved samme hash med ulik verdi beholdes den gamle verdien i Qt-backup.
- Logoer: innholdsadressert; hvis den gamle kopien samsvarer med filnavnets
  SHA-256 og den nye ikke gjør det, erstattes den korrupte kopien etter sikring.
  Absolutte, eldre logo-referanser i QSettings får ny verifisert filsti hvis
  de peker til en flyttet DWM-mappe. Eksterne logostier beholdes.
- Innstillinger: gjeldende verdi vinner, manglende nøkler fylles inn rekursivt.
  Metadata-/tekstmaler kopieres med nytt navn ved ulikt innhold.
  Lokale erfaringsmerknader samles etter case-ID, gjeldende verdi vinner.
- Bruker-ID, SQLite, JSONL og ukjente filtyper med ulikt innhold: ingen
  uverifisert databasesammenslåing; gjeldende fil vinner, begge bevares.
  Tidligere aktiv profil eller valg ved konflikt gjøres tilgjengelig via
  originalen, uten å endre gjeldende profil automatisk.
- Ukjent/ugyldig profilformat, låste filer, navnekollisjoner mellom fil og
  mappe, reparse-punkt eller annen feil håndteres konservativt. Ved feil som
  hindrer sikker flytting stoppes oppstart med melding. Ingen sletting.
  Flytting på tvers av fysiske volumer krever separat manuell avklaring;
  en kilde på annet volum blir liggende urørt.

## Akseptanse

Syntetiske tester dekker migrering, konfliktkopi, idempotens, avbrudd,
symlink og testisolasjon. Native Qt-test krever PySide6. Praktisk Windows:
sjekk profiler og logoer, standardtekster, konfigurasjon, historikk,
GUI-layout, ny oppstart og test.bat native. Hold Source/Work uendret.
