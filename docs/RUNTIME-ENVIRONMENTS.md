# Kjøremiljø og plattformstøtte

Dette dokumentet er autoritativt for hvilke kjøremiljøer Noark 5 Workflow Manager faktisk støtter i dag, hvilke miljøer som er teknisk mulige, og hvilke plattformbindinger som må håndteres videre.

## Status nå

### Testet og støttet

Dagens utviklings- og testbaseline er **Windows desktop**. Lokal headless/CLI-kjøring med `n5wf` er også implementert og praktisk verifisert på Windows i v0.1.2-a7.

Fra v0.1.2-a8 har Windows-installasjonen tre brukerprofiler:

- GUI + CLI
- GUI
- CLI

Core er felles for GUI og CLI og er ikke et separat brukervalg. Installert profilstatus lagres per bruker i `%LOCALAPPDATA%\Programs\Noark5WorkflowManager\install-state.json`. Core regnes som aktiv så lenge GUI eller CLI er registrert installert. Deinstallasjon av ett grensesnitt beholder derfor Core dersom det andre fortsatt er installert.

Generelle Python-avhengigheter avinstalleres ikke automatisk. De kan være delt med andre Python-programmer og eies derfor ikke eksklusivt av Workflow Manager-installasjonen.

Normal GUI-prosedyre er:

1. `install.bat` når avhengigheter er nye eller endret.
2. `test.bat`.
3. Kontroller at testene består.
4. `start.bat`.
5. Praktisk test av relevante GUI-/workflow-funksjoner.

Installer kan brukes interaktivt eller direkte:

```text
install.bat all
install.bat gui
install.bat cli
```

`deinstall.bat` har de samme profilvalgene og krever eksplisitt `Ja` før endringer utføres.

CLI kan etter CLI/all-installasjon brukes fra terminal uten at GUI-et startes, for eksempel:

```text
n5wf --help
n5wf jobs check <file.n5jobs>
n5wf jobs run <file.n5jobs>
```

Den autoritative kommandoreferansen ligger i `CLI.md`.

At Python-kjernen kan være portabel betyr ikke at et annet operativsystem regnes som støttet før installasjon, oppstart og testregime er etablert og praktisk verifisert der.

## Plattformbindinger i dagens løsning

Selve applikasjonskjernen er i liten grad bundet til Windows.

I hovedsak plattformuavhengig:

- Python-kode og `pathlib`
- Noark 5-kildemodell
- XML-behandling
- TAR/pakking
- SHA-256 og annen filbasert kontroll
- DIAS-logikk
- Job/Batch-modell
- `JobPreflight`, `JobRunner` og `BatchRunner`
- `.n5jobs`-format
- operations/executor-kontrakten
- selve CLI-logikken i `noark5_workflow/cli.py`
- `customtkinter`, `lxml` og `psutil` finnes for flere desktop-plattformer

Windows-spesifikt i dagens distribusjon:

- `install.bat`
- `deinstall.bat`
- `start.bat`
- `test.bat`
- bruk av Windows `py` launcher i disse skriptene og dagens Windows CLI-launcher
- registrering av CLI-launcher i brukerens Windows `PATH`
- installasjonsstatus under `%LOCALAPPDATA%`
- enkelte konvensjoner for bruker-/applikasjonsdata

`.bat`-filene skal betraktes som launchere og test-/installasjonshjelp, ikke som applikasjonslogikk. Ny core- eller operations-kode skal ikke gjøres Windows-avhengig uten et dokumentert behov.

## Brukerdata og arbeidsstatus

Runtime-data skal ikke være avhengig av Git-repository eller installasjonsmappen.

Automatisk arbeidsstatus/jobbliste skal lagres per bruker i et egnet application-data-område. På Windows brukes normalt et område under `%LOCALAPPDATA%`.

Installasjonsstatus (`install-state.json`) er teknisk installasjonsmetadata og skal holdes adskilt fra jobblister, runtime-state, logger og brukerens faglige data. `deinstall.bat` skal ikke slette slike brukerdata.

Fra v0.3.2-a13 brukes `app.user_data_v032_a13.data_root()` for lokal
brukertilstand, inkludert tidligere repo-lokal `config.json`.

- Windows: `%LOCALAPPDATA%/IKAMR/DataWorkflowManager`
- Andre plattformer: `$XDG_DATA_HOME/IKAMR/DataWorkflowManager`, med
  `~/.local/share` som fallback.

Se [USER-DATA](storage/USER-DATA.md) for migrering og konfliktbevaring.
Installasjonsmetadata for installert program er fortsatt separat.

En framtidig lokal SQLite-database for jobb-/arbeidsflytdata skal følge samme prinsipp og ligge i egnet applikasjonsdataområde, ikke i repository/installasjonsmappen. SQLite er foretrukket kandidat, men skjema er ikke låst.

## Lokal headless/CLI-kjøring

Lokal CLI/programmatisk styring skal skilles fra framtidig remote server/worker.

Fra v0.1.2-a7 finnes `n5wf` som lokal CLI på Windows. Den bruker samme lokale jobb-/workflow-/`LocalExecutor`-lag uten at desktop-GUI-et er startet. Dette gir scriptbar og automatiserbar kjøring på en enkelt maskin uten at nettverksserver, autentisering eller remote worker er nødvendig.

Fra v0.1.2-a8 kan CLI installeres som egen profil (`install.bat cli`) eller sammen med GUI (`install.bat all`). CLI-deinstallasjon fjerner `n5wf`-launcheren, PATH-registreringen og Workflow Managers installerbare CLI-pakke, men ikke generelle Python-avhengigheter. Dersom GUI fortsatt er registrert installert, beholdes Core-status.

Se `CLI.md` for gjeldende kommandoer og exit codes.

## Windows Server, RDS og Terminal Server

### GUI på Windows Server/RDS

Det finnes ingen kjent fundamental arkitekturhindring for å kjøre dagens desktop-GUI i et Windows Server/RDS-/Terminal Server-miljø.

Før dette erklæres som støttet bør følgende testes:

- installasjon og oppstart per/felles installasjon
- Tk/CustomTkinter i RDS-sesjon
- per-user config og autosave
- tilgang til lokale og delte lagringsområder
- UNC-/nettverksstier der de brukes
- samtidige brukere
- output/resource locking mellom appinstanser
- filrettigheter og lange stier
- praktisk kjøring av representative Noark 5-jobber

Citrix, Azure Virtual Desktop og VMware Horizon ligger konseptuelt nær samme modell når programmet faktisk kjører i et Windows-brukermiljø.

### Headless server/worker

Dagens program har `LocalExecutor` og lokal headless CLI. Dette er ikke det samme som en nettverksbasert headless workflow-server/worker. Arkitekturen har en eksplisitt grense for senere `RemoteExecutor`, men en komplett server/worker er **ikke implementert**.

En framtidig serverløsning må blant annet håndtere:

- API/protokoll mellom klient og server
- autentisering og autorisasjon
- TLS
- varig jobbkø
- worker-prosesser
- status og fremdrift
- stopp, retry og senere resume/checkpoints
- mapping av lagringsreferanser
- revisjonslogging
- isolasjon av filstier og samtidige jobber

For store arkivuttrekk skal klienten normalt sende jobbreferanser og stabile lagringsreferanser, ikke laste hele uttrekket gjennom GUI/API.

Den framtidige server-/API-modellen bør gjenbruke samme jobb-/kommandomodell som lokal GUI/CLI der det er praktisk, men lokal CLI er ikke avhengig av at serverdelen først implementeres.

## Linux

Linux desktop vurderes som realistisk uten redesign av core.

Det som minst må etableres og testes:

- `install.sh`
- `start.sh`
- `test.sh`
- bruk av `python3`
- tilgjengelig Tk/Tcl i operativsystemet
- installasjon av Python-avhengigheter
- case-sensitive filsystem
- filrettigheter
- application-data-path
- mountede nettverks-/lagringsområder
- eksterne verktøy og deres executable paths

Linux skal ikke beskrives som støttet før denne kjeden er praktisk testet.

CLI-kjernen er en naturlig kandidat for Linux/headless bruk, men `n5wf` er foreløpig bare installasjons- og brukertestet på Windows.

## macOS

macOS desktop vurderes også som realistisk, men er ikke dagens testede plattform.

Det må blant annet etableres/testes:

- `python3` og riktig Tcl/Tk
- install/start/test-skript eller pakket `.app`
- application data under `~/Library/Application Support/...`
- filstier og rettigheter
- packaging, signering/notarization dersom programmet distribueres som vanlig macOS-applikasjon
- eksterne verktøy

CLI-kjernen kan i prinsippet være enklere å portere enn desktop-GUI-et, men skal ikke omtales som støttet på macOS før den er testet der.

## Android og andre mobile plattformer

Dagens Tk/CustomTkinter-GUI er ikke et naturlig Android-grensesnitt.

Core-logikk kan i prinsippet gjenbrukes, men en native mobilklient ville kreve et annet GUI-lag. For arkivarbeid med store uttrekk er en bedre langsiktig modell normalt:

```text
Android / iPad / annen klient
            |
            v
         Web/API
            |
            v
      Workflow Server
            |
            v
          Worker
```

Mobilen blir da kontroll-/statusklient og behandler ikke store Noark 5-uttrekk lokalt.

## Webklient

En framtidig webklient kan gi ett brukergrensesnitt for:

- Windows
- Linux
- macOS
- Android
- iPadOS
- Chromebook og andre nettleserplattformer

Webklient forutsetter server/API og er derfor et senere lag, ikke en erstatning for dagens lokale desktop-GUI nå.

## Container / Docker / Podman

Containerisering vurderes som mest relevant for framtidig backend/worker, særlig på Linux.

Desktop-GUI skal ikke containeriseres bare for å oppnå portabilitet. Core, operations og headless worker er de naturlige containergrensene. CLI-kjernen kan også være relevant i container-/headless-sammenheng når installasjon og drift for slikt miljø er etablert.

## Pakket Windows-applikasjon

En framtidig Windows-pakke/executable kan gjøre at sluttbrukere ikke trenger egen Python-installasjon eller å forholde seg til `install.bat`.

Dette endrer distribusjonen, ikke operations/executor-arkitekturen.

## Utviklingsregler for portabilitet

Ved ny utvikling skal vi:

1. unngå nye hardkodede Windows-stier
2. bruke `pathlib` og plattformuavhengige Python-API-er når mulig
3. holde `.bat`, `.sh` og eventuell packaging utenfor domenelogikken
4. holde core/operations uavhengig av GUI
5. holde jobb-/workflowfunksjoner i et delt lag som kan brukes av GUI, CLI og senere API
6. kapsle eksterne programmer i adaptere med konfigurerbar executable/path
7. lagre runtime-state og brukerinnstillinger utenfor source repository/installasjonsmappe
8. bevare operations/executor-kontrakten slik at lokal og senere remote kjøring kan bruke samme operasjoner
9. teste et miljø eller grensesnitt før dokumentasjonen kaller det støttet

## Prioritert retning

En naturlig utviklingsrekkefølge er nå:

1. Windows desktop
2. lokal CLI/programmatisk styring på Windows – første nivå implementert i v0.1.2-a7
3. profilbasert Windows-installasjon for GUI + CLI / GUI / CLI – implementert i v0.1.2-a8
4. Windows RDS/Terminal Server
5. headless worker/server på Windows og/eller Linux
6. webklient
7. Linux/macOS desktop dersom behovet tilsier det
8. native mobilklient bare dersom webklient ikke dekker behovet

Se også `ARCHITECTURE.md` for kjørebackend og servermodell, `CLI.md` for implementert CLI, `INTERFACE.md` for generelle og planlagte grensesnitt og `TESTING.md` for dagens testregime.
