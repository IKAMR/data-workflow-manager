# Jobs and batches

## Husket stasjon for jobbliste (a19)

Når en v5-jobbliste peker på tidligere stasjon og Work-identiteten
verifiseres på en annen, velges én åpning, husk stasjon for denne
jobblisten eller avbryt. Husket valg er per Windows-bruker/klient og
normalisert absolutt jobblistesti. Det lagres atomisk som én JSON-fil
per listesti under `%LOCALAPPDATA%/IKAMR/DataWorkflowManager/joblist-drive-preferences/`.
Filnavn og Work-referansesignatur er SHA-256, ikke rå stier.
De verifiserte stasjonsparene er lagret, ikke et Windows-alias.

Ved gjenåpning må fersk oppdagelse gi samme par og v5-referansesignatur.
Uendret status/aktiv jobb påvirker ikke signaturen. Ny listesti,
endrede referanser eller nye stasjonspar krever ny bekreftelse dersom
det er behov for relokalisering; uverifiserte kandidater brukes ikke.
Ved manglende disk beholdes eksisterende offline-håndtering.
Verifikasjonen er av logisk Work-identitet, ikke fysisk serienummer.
Valget kan glemmes fra Eksisterende jobber i begge arbeidsmoduser.

Preferansen endrer ikke jobblistefilen eller historisk Work ved
bekreftelse. Ordinær lagring kan fortsatt lagre aktuelle Work-stier
som før. Lokal preferanse følger ikke med til en annen klient eller
ny listesti. Ingen ny kontroll, ACL-endring eller Source-endring.

## Work-tilgangsdialog (a18)

Resultatbanner viser ordinær lesekontroll, ikke en ny uttrekkskontroll.
Første måling i dialogøkten er førgrunnlaget; etterkontroll viser
aktuelle antall. Historikk kan fortsatt ha fire rader når aktive avvik
er null, men de er merket lesbare med hake. Grønn status krever full
og komplett kontroll, samme antall observerte som lesbare, ingen aktive
avvik og ingen uverifisert historikk. Administratoroperasjonens kode
0 er ikke alene tilstrekkelig. Planstatus (ingen forslag) er separat
fra ordinær tilgangsstatus. Ingen policy-, kilde- eller ACL-endring
utføres av presentasjonen. Ingen påstand om kollegas tilgang.

Modale Work-dialoger plasseres over aktuell eier på samme skjerm
med tidligere normal størrelse, men ikke absolutt posisjon (a17-r02).
Separat Windows UAC-hjelper er uendret.

## Work-tilgangsdialog (a17)

I én aktiv dialogøkt beholdes historikk per observert relativ sti.
Ordinær tilgangskontroll viser faktiske avvik og positive leseresultater;
tidligere rader som ikke leses på nytt er ikke verifisert. Ingen antakelse
om at fravær fra ny avviksliste betyr reparert, eller at lesbar sti
beviser årsak eller innholdsintegritet. Historikken er ikke et persistent
reparasjonsregister og endrer ikke lagrede kontrollresultater.

Reparasjonsplanen har separat omfang: hele kjente publiserte filsett eller
én eksplisitt valgt fil. Strukturerte sperrer knytter scope og konkret
feilobjekt til ordinære observasjoner. Alle errors sperrer alle endringer
som tidligere. Ved UAC vises lokal ordinær snapshot som kontekst,
ikke rettighetsgrunnlag; for store snapshots beholdes hele listen i
ordinær DWM uten å overføre den i Windows-kommandolinjen. Forhøyet
hjelper leser egen plan og må få uttrykkelig bekreftelse. Etter forsøk
(også avslag eller avbrudd) følger ny lesekontroll i ordinær brukerprosess.
Kilde-/Work-binding, ACL-backup, hash- og journalføringskontrakt er uendret.

## Work-tilgangsdialog (a16)

Samme autoritative Work-kontroll og reparasjon, ingen ny operasjonskjede.
Tabellstatus, objekttype, navn og full relativ sti; valgt rad har
detaljfelt. Sortering er presentasjon, ikke endring av reparasjonsmål.
Uklar type ved mislykket stat vises som ukjent og sperrer individuell
filreparasjon. Kjente publikasjonssett undersøkes med eksisterende
a14/a15-plan, som nå viser foreslått/ingen endring/sperret og valgt
objekts DACL/forelder-DACL. Åpning, markering, sortering, Kontroller på
nytt og Lukk endrer ikke rettigheter. Eventuell reparasjon er fortsatt
separat og eksplisitt bekreftet; UAC-hjelper er uendret.
Qt-tabellbredder lagres lokalt per audit/plan, kan tilbakestilles;
dialoggeometri gjenbruker felles fit_window. Native akseptanse gjenstår.

## Generell Work-tilgang (a15)

Automatisk kontroll er lesende, aldri ny kjøring eller ACL-reparasjon.
Ved jobblisteåpning kontrolleres autoritativ Work med job.json/UID.
Første åpning per klientøkt og rotidentitet, flytting og gjenhenting gir full
tilgangsinventering; senere åpning lett kontroll. Ny Work-registrering
gir lett kontroll, målmappe-probe og forelderarvdiagnose.
Automatisk arbeider leser i bakgrunnen, varsler ved avvik og skriver
ikke jobstatus. Ingen automatisk skanning av vilkårlig tilkoblet disk.

Manuell **Eksisterende jobber → Kontroller og reparer Work-tilgang…**
inventerer hele valgt Work, begrenset til 250 000 observerte objekter.
Lett kontroll er begrenset til 2 000 objekter og kjente publikasjonsgrener.
Lesing åpner én byte per ordinær fil; på Windows brukes Win32 for
å bevare tilgangs- og delingsfeilkoder. Utilgjengelige mapper, lenker,
begrensning eller avbrudd gir avgrenset/ufullstendig dekning; antall
gjelder observerte objekter. Manglende kjente A260-/leveransefiler
eller filer som forsvinner under skanning markeres; dette er ikke
en komplett inventar-/hashvalidering av alle forventede Work-filer.

Reparasjon er atskilt fra inventering: velg kjent a14-publikasjonssett
eller én konkret utilgjengelig ordinær fil i Work-undermappe.
Vis eksakte DACL-er og forelders policy, krev bekreftelse og gjenverifiser
plan. Gjenbruk a14-journal, SHA-256 og lenke-/Source-/UID-sperrer.
Ingen reset av Work-rot, tilfeldige mapper, eierskifte eller generelle
grupper. En utilgjengelig mappe utenfor kjent sett må avklares av IT
med de tilsiktede tilgangs-/skjermingskravene. Ikke reparer fillås.

Ved sannsynlig rettighetsfeil kan bruker velge **Prøv som administrator**.
DWM ber eksplisitt om Windows UAC (ShellExecuteExW med runas) for en
fast separat Python-hjelper, ikke forhøyet hovedapp eller vilkårlig
kommando. Hjelper bruker isolert interpreter med standardbibliotek/Tk,
ny plan og eksplisitt godkjenning før ACL-endring. UAC-avslag, feil
eller manglende rettighet stopper; ingen overtakelse av eierskap.
Ved annen administratorkonto ligger journalen i den kontoens kanoniske
AppData/IKAMR/DataWorkflowManager/work-access. Etter retur leser ordinær
DWM på nytt. Samtidig Work-skriving fra annen klient må unngås.
Native UAC, Tk-tilgjengelighet og sikker drift under alternative kontoer
må verifiseres på Windows. Se Microsofts ShellExecuteEx-dokumentasjon.

Rapportdialogens eksisterende arbeider kontrollerer Work og målmappe før
generering og frossen pakkes lesetilgang og målmappe før eksport.
Win32-mappeprobe åpner håndtak for opprettelsestilgang uten å skrive;
opprettelse og publisering kan likevel feile senere. Eksisterende
evidens-/manifest-/mottakerkontroll endres ikke. Ingen UAC automatisk
ved rapporteksport; velg tilgjengelig mål eller reparer Work særskilt.

Praktisk akseptanse: a14.3 skjermbilder bekrefter E: → D: og 19/19
deljobber uendret; Windows nektet tilgang til A260-mappe. a15 må prøves
på ordinær konto, med innvilget og avbrutt UAC, faktisk NTFS og
kollegaens konto før ferdig akseptanse. Årsaken til gamle ACL-er er
ikke sikkert diagnostisert.

## Eksisterende Work – kontroll og reparasjon av tilgang (a14 r03)

Inngang: **Eksisterende jobber → Kontroller og reparer Work-tilgang…**
i Enkel og Avansert modus for valgt eksisterende jobb. Dette er
klientvedlikehold, ikke etterarbeid, evidensrevisjon eller depotvedtak.
Krever Windows, ledig GUI/kjøring, autoritativ job.json med riktig UID,
aktuelle Source- og Work-stier uten overlapp. Kontroll er lesende.
Junction/reparsepunkt, symlink, hardlink og ufullstendige/ukjente
A260-mapper sperrer endring. Bruk samme disk og ingen konkurrerende
skriving fra andre klienter under reparasjon.

- Avgrenset til publiserte A260-mapper under
  `noark5_evidence/a260_exports_v023_a6/<run>/` med nøyaktig
  `funn.csv`, `funn.jsonl`, `manifest.json`, samt
  `delivery-funn.csv`, `delivery-funn.jsonl` og `delivery-validation.json`
  under `noark5_reports/depot_validation/<run>/`. Andre filer og
  Work-rot endres ikke. Ingen bred rekursiv reset.
- Diagnose: beskyttet DACL, eksplisitte ACE-er og manglende forventet
  forelderarv gir forslag, ikke bevis på feil eller effektiv tilgang
  for en annen bruker. Forelders DACL vises. Operatøren må bekrefte
  at denne er depotets godkjente policy; ellers avbryt. Ingen automatisk
  granting, eierskifte eller privilegieheving.
- Før første endring sammenlignes planen på nytt. Alle berørte
  originale DACL-er lagres som SDDL med relative stier og SHA-256 i
  lokal, separat journal under
  `%LOCALAPPDATA%/IKAMR/DataWorkflowManager/work-access/`.
  Denne lokale journalen kan inneholde stier/SID-er, ikke del ukritisk.
  Ingen journal skrives i Work eller Source. A260-mappe repareres først,
  deretter de kjente filene; ingen /T. icacls /reset bruker arvet DACL;
  se [Microsofts icacls-dokumentasjon](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/icacls).
- Kontrollerer objektidentitet, DACL og filenes SHA-256 før/etter.
  Dette verifiserer bytebevaring, ikke ny validering mot kildemanifest.
  På feil stopper reparasjon; tidligere endringer kan være utført.
  Journalens backup og forsøks-/verifikasjonslinjer gjør dette synlig.
  Ikke automatisk rollback: autorisert IT kan restaurere DACL fra
  Access-SDDL med Get-Acl, SetSecurityDescriptorSddlForm(Access) og
  Set-Acl for eksakt bekreftet objekt, mappe før barn, etter kontroll
  av gjeldende identitet og SHA-256. Eier/SACL skal bevares.
- Ved manglende lesetilgang eller ACL-rettighet: bruk opprinnelig
  autorisert bruker eller IT, ikke ta eierskap til hele Work. Ufullstendig
  grunnlag blokkerer reparasjon. Forelders policy kan også være feil;
  dette må avklares separat. Test på kollegaens klient og kontroller
  manifest/hashes samt fullstendig ZIP før overføring. Historiske
  filbytes, jobbstatus og faglige beslutninger skal ikke endres.

Implementert og syntetisk testet; native Windows/NTFS og andre kontoer,
Qt-livssyklus, gjenoppretting fra backup og nettverksvolumer gjenstår som
praktisk akseptanse. Omfanget er de kartlagte produsentene, ikke generell
ACL-revisjon av hele Work.


## Etterarbeid og eldre jobber (a9 / planlagt a10)

Eksisterende etterkontroll kan oppdatere avhengige A210–A260-operasjoner
uten å nullstille historisk fullført jobb. A29 er derimot et avledet
dokumentregister, med behovsstyrt klargjøring i a9. Mål for a10:
godkjent ny kjøreplan inkluderer nødvendig klargjøring, mens eldre
Work undersøkes og kan klargjøres selektivt. Status holdes separat fra
teknisk fullført og faglig godkjenning. Se [etterarbeid og evidensavhengigheter](workflow/ETTERKONTROLL-OG-EVIDENSAVHENGIGHETER.md).
A270/A280 er fortsatt valgfrie; dette dokumenterer ingen endret kjørelogikk.

Introduced in v0.1.1. Job persistence, editing, checkpoints and controlled rerun are now part of the current development baseline.

## User-facing hierarchy

1. **Jobber** – oversikt over én eller flere jobber.
2. **Workflow** – detaljert arbeidsflate for én aktiv jobb.
3. **Resultater** – senere eget aggregert resultatnivå.

Scheduler og Worker er tekniske lag og skal normalt vises som status, ikke som egne hovedvinduer.

Denne hierarkien beskriver GUI-flaten, men Job/Jobbliste/Workflow-modellen er ikke avhengig av desktop-GUI-et. Fra v0.1.2-a7 bruker lokal CLI de samme jobbobjektene og samme executor-/workflowsemantikk for kontroll og kjøring av eksisterende jobblister. Senere API skal bygge videre på samme modell.

## Core model

```text
Jobbliste
├── JOB-001 -> source A -> workflow A -> output A
├── JOB-002 -> source B -> workflow B -> output B
└── JOB-003 -> source C -> workflow C -> output C
```

Én Job eier sin egen kilde, workflow, operasjonsparametre, utdata, status, execution cursor og kjørelogg.

Jobbtilstand skal eies av jobb-/workflowmodellen, ikke av GUI-state alene.

## Brukeridentitet, jobbeier og utførende bruker

Fra a18 skilles det mellom **jobbeier** og **utførende bruker**.

- Nye jobber som opprettes i GUI får et snapshot av aktiv registrert bruker: `owner_user_id`, `owner_username`, `owner_name` og `owner_email`.
- `owner_user_id` er den stabile tekniske identiteten. Snapshot-feltene gjør historikken lesbar også dersom registrerte brukeropplysninger senere endres.
- Jobbeier skal ikke omskrives automatisk når jobben kjøres på nytt av en annen bruker.
- En blank ny jobb er fortsatt et disponibelt utkast selv om eieridentitet er satt. Eieridentitet alene skal derfor ikke gjøre utkastet historisk signifikant.
- Eldre/importerte jobber uten eierfelt er gyldige og forblir eksplisitt uten registrert eier til en senere, bevisst eierskapsfunksjon eventuelt innføres.
- Hver kjøring registrerer i tillegg **utførende bruker** fra runtime-konteksten. Dette er brukeren som faktisk startet den aktuelle kjøringen og kan være forskjellig fra jobbeieren.
- Skillet er nødvendig for framtidig serverdrift, tilgangskontroll, kø og eventuell eksplisitt overføring/delegering av jobber.

Dette er en generell jobb-/runtime-kontrakt og er ikke bundet til PREMIS. PREMIS og andre loggformater kan bruke den samme identiteten etter sine egne formatregler.

## Persistente jobblister

Jobblister kan lagres og åpnes som `.n5jobs`.

Jobblista er brukerens eksplisitte, varige lagring. Store Noark 5-uttrekk bygges ikke inn i jobblistefila; kilde og output refereres med plassering.

Full crash-safe autosave/recovery av ulagrede endringer er ikke implementert ennå. Det er planlagt separat under app-workspace.

`.n5jobs` er også den implementerte inngangen for CLI-basert kontroll og batchkjøring i v0.1.2-a7. Filformatet er ikke GUI-spesifikt.

## Gjenbruk av eksisterende Work-jobber og klientmapping

Fra v0.3.0-a14 har Enkel og Avansert en felles inngang **Eksisterende
jobber…**. Velg **Koble til tidligere stasjon…** når samme disk eller
nettverksdeling har ulik stasjonsbokstav på to klienter. Oppgi tidligere
og nåværende bokstav (syntetisk eksempel: F: og G:). DWM oppretter en
ekstra, klientlokal Windows-alias til samme rot i gjeldende brukerøkt,
etter eksplisitt bekreftelse. Nettverksdeling kobles med Windows' eget
mapping-API; lokal disk med SUBST. Eksisterende mapping beholdes dersom
den allerede peker til samme rot; en opptatt/reservert bokstav erstattes
ikke. Ingen passord innhentes. Etterpå åpnes eksisterende jobbliste på nytt
eller en ny opprettes. Mapping må eventuelt gjentas etter ny innlogging.

Fra v0.3.2-a14 undersøker Qt automatisk v5-jobblistens Work-referanser
ved åpning, også ved gjenåpning ved oppstart. DWM prøver samme relative
manifeststi og verifiserer stabil jobb-UID, Work-sti og eventuell Source-mappe
på samme stasjon. Verifisert stasjon for den åpnete jobblisten foretrekkes.
Ved bekreftelse brukes den faktiske stasjonen direkte for den valgte jobben.
Tidligere bokstav kan være opptatt: ingen SUBST, endring av stasjonsbokstav
eller nettverksmapping er nødvendig. Flere alternative treff uten en
verifisert jobblistestasjon krever manuell avklaring.

Ved vanlig åpning beholdes Work-definisjon og historiske byteoriginaler.
Operative stier rebases bare under registrerte jobbrøtter. Ved normal lagring
beholdes uendrede opprinnelige definisjonsstier, brukte bokstaver registreres
og jobblisten peker til den faktiske Work-manifeststien. Lesere gjenbruker
jobblokasjon med eksisterende UID-, hash- og Source-kontroller. Ikke endre
historiske rapporter, manifest-hasher eller teknisk/faglig status. Dette
gjelder v5 og samme relative mappestruktur; andre flyttinger krever avklaring.

A260 og avleveringsvalidering publiserer permanente Work-filer fra unik staging.
På Windows brukes fra a14 standard mappeopprettelse (arv fra Work-forelder)
i stedet for private temp-mapper. Python 3.13+ kan gi temp-mappen en eksplisitt
brukerspesifikk DACL; flytting innen samme NTFS-volum kan bevare den. Ikke
endre eldre ACL-er automatisk. Ved tilgangsfeil: lukk programmet, kontroller
NTFS-rettigheter på berørt fil/mappe og forelder (f.eks. `icacls` uten
endringsparametre); la ansvarlig administrator gjenopprette godkjente
Work-rettigheter bare der nødvendig. Pakken skal ikke anses komplett før alle
filer kan leses og manifest/hash er verifisert. Reparasjon krever ikke ny
uttrekkskontroll dersom opprinnelig evidens fortsatt er komplett.

**Hent jobb fra Work…** åpner den autoritative `job.json` i eksisterende
DWM-arbeidsmappe, viser jobbidentitet, status, Source og Work, og gjenbruker
`recover_job_from_work` etter bekreftelse. Source må være tilgjengelig.
Den gamle jobb-UID-en, status, kontrollpunkt og Work-referanse beholdes.
En kolliderende visnings-ID (JOB-nnn) får nytt lokalt alias; duplikat-UID
avvises. Gjenta for flere jobber. Lagre den aktive jobblisten som vanlig.
Selve hentingen endrer ikke Work; ordinær senere lagring følger Work-first-
kontrakten (inkludert jobbens alias). Jobblister er referanser, ikke
uavhengige kopier av samme autoritative jobb. Ikke rediger/kjør samme
arbeidsjobb samtidig fra flere klienter.

Ingen automatisk rekjøring, endring av kildedata, omskriving av historiske
absolutte stier eller flytting av filer. Dette er kompatibilitet for samme
rot, ikke tillatelse til å koble en annen uttrekkskopi under gammel bokstav.
Hvis den relative plasseringen er endret, kreves en særskilt kontrollert
flytting. Den gamle manuelle aliasfunksjonen er et valgfritt eldre verktøy,
ikke en forutsetning for v5-portabilitet. Eksisterende verifikasjon
av kilde/evidens/indekser gjelder fremdeles; alias alene er ikke
integritetsverifikasjon.

## Redigering og ny kjøring

Eksisterende jobber kan redigeres. Endring av workflow eller relevant operasjonskonfigurasjon skal invalidere gammel execution cursor når den ikke lenger er gyldig.

En tidligere ferdig eller feilet jobb kan kjøres på nytt etter eksplisitt bekreftelse. Ny kjøring skal ikke stille slette eller overskrive tidligere historikk.

GUI bruker brukerbekreftelse. CLI-et bruker eksplisitt `--rerun` for jobblister som inneholder terminale jobber. Samme sikkerhetsprinsipp skal bevares ved senere API-styring. Se `CLI.md` for gjeldende CLI-kontrakt.

## Kontrollpunkter og fortsettelse

En workflow kan ha kontrollpunkt etter operasjoner. I workflow-raden vises et aktivt kontrollpunkt med det fylte stoppsymbolet `■`; ingen symbol betyr at workflowen går direkte videre.

Når et kontrollpunkt nås:

- jobben får status `Venter ved kontrollpunkt`
- neste operasjonsindeks lagres
- brukergrensesnittet tilbyr `Fortsett workflow`
- fortsettelse starter på neste operasjon i stedet for å kjøre ferdige operasjoner på nytt

Praktisk ende-til-ende-test av stopp, restart og fortsettelse krever minst to reelle operasjoner i samme workflow.

Den underliggende `JobRunner` støtter execution cursor/checkpoint-semantikken uten GUI-avhengighet. Fra v0.1.2-a11 er fortsettelse også en eksplisitt delt Core-kontrakt gjennom `JobRunner.continue_job()`. Den validerer ventestatus, execution cursor og at ventetilstanden faktisk følger et kontrollpunkt, og gjenbruker deretter ordinær `JobRunner.run()` fra neste operasjon.

CLI eksponerer dette som:

```text
n5wf jobs continue <file.n5jobs> --job <job-id>
```

GUI-et bruker den samme `continue_job()`-kontrakten når aktiv jobb står `Venter ved kontrollpunkt`. Dermed har GUI og CLI samme styringssemantikk for fortsettelse.

## Start alle og BatchRunner

`Start alle` kjører jobbene sekvensielt på lokal worker. Den samme underliggende batchsemantikken ligger fra v0.1.2-a5 i GUI-uavhengig `BatchRunner`, som også brukes av CLI-et i a7.

- Hver jobb har egen status, fremdrift, melding og jobbspesifikk logg.
- Aktiv jobb skal være tydelig i hovedvindu og Jobber-vindu.
- Batch kan inneholde jobber som ender `Ferdig`, `Feil`, `Venter` eller `Hoppet over`.
- `Stopp` i GUI skal hindre at nye jobber startes etter at aktiv kjøring er avbrutt.
- Overordnet run-logg beskrives i `APP-WORKSPACE-AND-RUN-LOGS.md`.
- CLI kan kontrollere, kjøre og fortsette eksisterende `.n5jobs` med `n5wf jobs check`, `n5wf jobs run` og `n5wf jobs continue`.

## Preflight

`JobPreflight` er GUI-uavhengig og brukes til sikre kontroller/normaliseringer før kjøring. Dette omfatter blant annet stale `RUNNING`, execution cursor, output-konflikter og identifisering av jobber som krever eksplisitt rerun-beslutning.

GUI bestemmer hvordan brukeren spørres. CLI representerer den samme beslutningen maskinrettet, blant annet gjennom `--rerun`.

## Per-jobb konfigurasjon og jobbisolasjon

Konfigurerbare operasjoner skal ha parametre lagret på Job-objektet. `operation_params` på jobbobjektet er autoritativ konfigurasjon for jobben.

Mutable operasjonsobjekter eller GUI-state skal ikke lekke parametre fra én jobb til en annen.

Samme source kan brukes av flere jobber.

Forskjellige jobber i samme jobbliste skal ikke bruke samme `output_root`.

## Output/resource locking

Det opprettes en `.noark5-workflow-manager.lock` i eksplisitt valgt utdataområde mens en jobb kjører. Dette hindrer samtidige skrivere mot samme utdataområde.

Ved normal avslutning fjernes låsen automatisk. Etter maskin-/prosesskrasj kan en lås bli liggende igjen; den skal ikke slettes automatisk uten kontroll fordi den kan representere en faktisk aktiv annen instans.

Locking erstatter ikke kravet om forskjellig `output_root` for forskjellige jobber.

Locking-reglene gjelder uavhengig av om jobben startes fra GUI eller CLI, og skal også gjelde ved senere remote/server-grensesnitt.

## Historikk og resultater

PREMIS og andre historikkdata skal ikke overskrives stille ved rerun. Gjentatte kjøringer i samme jobbområde skal bevare relevant historikk.

Arbeidsresultater og testhistorikk er ikke det samme som innhold som senere finaliseres til AIC. Se `WORK-RESULTS-AND-AIC-FINALIZATION.md`.

## Execution layers

```text
Workflow -> Job -> Batch -> Scheduler -> Worker
```

Nåværende scheduler er lokal og sekvensiell. Parallellitet, prioritet, retry, pause/resume, persistent kø og remote workers kommer senere.

Klient-/styringslaget ligger konseptuelt foran denne kjeden:

```text
GUI / CLI / framtidig API
          |
          v
  JobPreflight / JobRunner / BatchRunner
          |
          v
   Job / Workflow layer
          |
          v
Workflow -> Job -> Batch -> Scheduler -> Worker
```

## Design rules

- Recursive discovery skal opprette/prekvalifisere Jobs, ikke kjøre direkte i GUI-loop.
- Store objekter skal ikke kopieres, pakkes ut eller hashes bare fordi de oppdages.
- Original/received sources er i utgangspunktet read-only.
- Hver jobb skal ha isolert output/proveniens.
- Remote/server execution skal bruke job specifications og storage references fremfor å sende store payloads gjennom GUI-et.
- Jobb- og workflowfunksjoner som skal være tilgjengelige fra flere grensesnitt skal ikke implementeres bare i GUI- eller CLI-handlere.

## Identity provider og servergrense

Brukeridentitet skal ikke hentes direkte fra lokal profilfil i Core.

```text
Desktop GUI -> LocalUserProfileIdentityProvider --\
CLI/API -------------------------------------------> UserIdentity -> Job/Runtime
Server -----> framtidig ServerIdentityProvider ----/
```

`UserIdentity` er transportnøytral og inneholder `user_id`, `username`, navn og e-post. Lokal desktop bruker foreløpig `LocalUserProfileIdentityProvider`. En senere server kan bruke database, katalogtjeneste, Entra ID eller annen autentiseringskilde bak samme provider-kontrakt.

Jobb-/workflowmodellen, event-systemet og loggformatene skal derfor aldri forutsette at `user-profile.json` finnes.


## Batchimport og kjøreprofil fra v0.3.0-a6

Ved oppdagelse av flere uttrekk skal hver jobb ha separat Source og Work.
DIAS-metadata kan utsettes til senere; manglende eller tvetydig info.xml
skal ikke hindre registrering av et gyldig Noark-uttrekk. Entydig METS kan
importeres; eldre info.xml og annen XML beholdes som separat kildeevidens
og skal ikke feilaktig registreres som kanonisk METS. Tvetydige eller
delte metadatafiler krever eksplisitt valg. Ugyldig/utilgjengelig XML
utsetter DIAS-importen. Ingen Source-endring ved oppdagelse.

Depotets kjøreprofil kan omfatte DWM, Siegfried, Arkade Noark og Arkade PRONOM,
samt A270/A280 som valgfri indeksering. Ved komplett profil kan planen
inneholde 19 deljobber; antallet bestemmes av faktisk plan og valg.
Hver jobb beholder teknisk status, resultatfiler og kjøregrunnlag.
Ferdig jobb er ikke faglig godkjenning. Se [kjørestatus](workflow/WORKFLOW_STATUS_PROGRESS.md)
for oppfølging av lagret status og fremdrift.

## Startvalg og ressursundersøkelse (v0.3.0-a16)

Tre eksplisitte startvalg: undersøk og godkjenn manuelt (standard),
undersøk og start automatisk etter godkjent undersøkelse, eller start
direkte med ordinære sikkerhetskontroller. Startvalget huskes lokalt for
jobblisten. A270 (metadata) og A280 (dokumenter) vises separat med
undersøkelsesstatus og tydelig valgfrihet. Metadata-only plan utløser
ikke full dokumentundersøkelse. Direkte start er ikke dispensasjon fra
tilgjengelig disk, reserve, kilde-/Work-kontroll eller indeks-preflight.

Startvinduet er ikke-modalt; hovedvinduet kan brukes mens brukeren venter.
Lukking av startvinduet skjuler det; gjenåpning og eksplisitt avbrudd
er tilgjengelig. Konkurrerende start er sperret. Endret kjøregrunnlag
krever ny plan; gjenbruk per upåvirket rad etter omfangsendring er videre arbeid.
Source-endring diagnostiseres med berørt sti og observerte før-/etterverdier;
katalogmetadataendring er ikke automatisk bevis på endret filinnhold.

## A17 – ventende plan og separat indeksarbeid

For én/flere jobber og i Enkel/Avansert er ressursdialogen ikke-modal.
Markert/valgt jobb i hovedvinduet er ikke nødvendigvis jobben i den
ventende planen. Én autoritativ kjede eier plan og indeksarbeid om gangen.
Ny oppstart eller endring av jobb-/Work-/Source-/Setup-grunnlag skal
ikke konkurrere med kjeden. Åpne vinduet igjen via «Vis indeks-/ressursvindu».
Eksplisitt start og ordinær preflight er fortsatt nødvendige; X på
ventende ordinær plan skjuler den som før (bruk Avbryt for å avslutte).
Manuelt ressursvindu og ventedialoger bruker sikker avbruddshåndtering.

### a26 – LABEL, Work-valg og mottaksevidens

LABEL er jobbens navn og skal følge den eksisterende jobbdefinisjonen
ved nyregistrering og godkjent navneendring. En påbegynt registrering
kan gjenbrukes eksplisitt bare når Source, Work og original kilde-XML
kan verifiseres mot foreløpig registreringsmarkør. Kanonisk Work
gjenopprettes via jobbregisteret, ikke nyregistreringsveiviseren.

Lagret status i Work-forslag er veiledende fra samsvarende job.json og
job-state.json; det er ikke en ny kontroll eller garanti for fullført jobb.
Mottakslogg kan registrere faktisk sammenligning mot oppgitt ekstern
SHA-256 og tidligere utførte mottaksoperasjoner med evidens. Skill
registrering fra gjennomført operasjon, kontrollutfall og godkjenning.


### Individuelt Work-valg i Finn flere

Felles aNN er et utgangspunkt. Opptatt Work gir neste ledige aNN for den
enkelte pakken. Dobbeltklikk i Work-kolonnen eller bruk Work-knappen for
å velge neste forslag, eksisterende Work med jobbdefinisjon og status,
eller angi en full Work-sti under profilens arbeidsområde. Valget er kun
en forhåndsvisning. Ved import kontrolleres samme sti, handling og UID på
nytt; en radfeil stopper ikke øvrige rader. Ved gjenbruk brukes den
eksisterende Work-registreringen, ikke ny kjøreprofil eller metadataimport.
Eksisterende jobbliste, kontrollhistorikk og kontrollpunkt bevares.
Ved flere plausible Source i samme pakke må operatøren velge én.

Ny og tom Work registreres fremdeles direkte på nøyaktig valgt sti,
med valgt kjøreprofil. Batchdialogen delegerer til register_choice,
som kontrollerer om valget fortsatt er gyldig før direkte registrering
eller gjenoppretting. Regresjonstest dekker tre nye direkte registreringer
med riktig Work-sti og deljobber gjennom denne inngangen.

## Første lagring og startforespørsel (v0.3.0-a29)

Før felles plan-/ressursdialog velges lagring av en ny jobbliste.
Enkel modus tillater fortsatt eksplisitt kjøring uten fil; Avansert krever
lagring. Avbryt (og avbrutt filvalg) starter ingen jobb. Oppstart sammenligner
alle jobb-ID-er, identiteter, Source-/Work-stier, status, plan og policy;
ved første, eksplisitte lagring tillates bare egen overgang til lagringssti.
En ny/annen jobbliste eller andre endringer forkaster godkjenningen.

Lagring er ikke kjøreautorisasjon. Etter planvalg gjelder fortsatt ordinær
preflight, individuell godkjenning av mappehandlinger/avvik, lagringskontroll
og engine-preflight. Første varige Work-ID tillates bare for samme utkastobjekt
med verifiserbar Work-referanse. Ved endring kan brukeren få tilbud om ny
ressursvurdering av samme jobber; aldri automatisk kjøring av annen jobb.
Endelig lagring reevaluerer godkjent grunnlag før worker. Et jobbskifte
skal ikke omdirigere den frosne listen over kjøreforespørsler.
