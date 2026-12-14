# Data Workflow Manager v0.3.0

Samlet release fra utviklingsserien v0.3.0-a1–a35, med v0.2.8 som
forrige ordinære release. Grunnlag: `dev-0.3.0-alpha`, commit
`1d1f5d4b4e73af5fa14c473ff32ece1e66078751` (a35).
Utgivelsesgrunnlag klargjort 2026-12-14.

## Hovedendringer

- **Faglig validering og innsyn:** felles inngangsoversikt med ni
  Noark-nivåer, individuelle analyser, kontroll- og dokumentdekning,
  arkivdelfiltre, sidevis veiledet KS og kildebundne vurderinger.
  DWM-, Arkade- og eksterne observasjoner holdes atskilt.
- **Filformater:** PUID-oversikt med MIN/MAX, enkeltfiler, kopihistorikk
  og faglig begrunnet tilordning av opprinnelig UNKNOWN til eksisterende
  PRONOM-ID eller lokal `tmp/nnn`. Felles `fil/nnn` kan brukes gjennom
  publisert masterkobling. Supplert klassifisering vises separat fra
  uendret Siegfried-evidens; lokale definisjoner kan foreslås for master.
- **Dokumentkopiering:** profilbasert mål, SHA-256-verifikasjon,
  fremdrift, manifest, feilliste, videreføring etter filfeil og nytt
  forsøk på feilede filer. Historiske kopier kan åpnes fra Kopihistorikk.
- **Jobb- og lagringsarbeid:** gjenbruk av verifisert Work med bevart
  UID, kontrollhistorikk og kontrollpunkt; klientlokal stasjonstilkobling,
  individuelt Work-valg i «Finn flere», DIAS LABEL og forklarende
  profilbaserte Work-forslag. Fysisk arbeidsområde og overføringsmanifest
  behandles separat fra DWM Work.
- **Indeksering:** ikke-modale ressurs- og indeksvinduer, separat
  forhåndskontroll og status for A270/A280, forbedret ressursgrunnlag,
  kapasitet og avbrudd/fortsettelse. A270s vilkårlige samlede metadatatak
  er fjernet mens individuelle sikkerhetsgrenser er beholdt.
  Indekskvitteringer leses i avgrenset, avbrytbar prosess.
- **GUI og logging:** tilpasning av kolonner og paneler, global A−/A+/A0,
  stabilisert knappestatus, kontekstlogg og lokal Applogg med
  forsøkskorrelasjon og skjermet teknisk eksport. Windows-publisering
  har avgrensede nye forsøk ved midlertidige låser.
- **Rapportering:** mottakeravgrenset rapportutkast med forhåndsvisning,
  hashbundet eksport, separat intern evidens og eksplisitt registrert
  depotbeslutning. Ingen automatisk deling eller godkjenning.

Se [CHANGELOG](../CHANGELOG.md) for de enkelte alpha-trinnene og
[versjonshistorikken](RELEASES.md) for tidligere releaser.

## Kompatibilitet og videre arbeid

Releaseovergangen endrer bare versjonsidentitet, dokumentasjon og
release-regresjonsdekning; ingen ny migrasjon eller omkjøring av
eksisterende kontroller kreves fordi alfasuffikset fjernes. Bevar
opprinnelig Source, Work, jobblister, faglige vurderinger og historikk.
Ikke omgå integritetskontroller ved reell endring av kildeevidens.
Teknisk fullføring betyr ikke faglig godkjenning eller full normativ
kravdekning. Full Saxon-paritet, samlet loggdekning, sikker
dekryptering/utpakking, antivirusmotor og praktisk Windows/SMB-,
DPI-, GUI- og indeksakseptanse er fortsatt oppfølging. Se
[konsolidert backlog](plans/DWM-BACKLOG-CONSOLIDATED.md) og
[GUI-ToDo](plans/GUI-TODO.md); utestående punkter lukkes ikke ved
versjonsbyttet alene.

## Verifikasjon før publisering

Den innsendte [a35-rapporten](test-results/v0.3.0-a35.md) viser
6140 tester: 6055 bestått, 0 feil, 0 kjørefeil, 85 hoppet over.
Dette gjelder alphaen, ikke sluttversjonen.

1. Kontroller at `version.py` og `pyproject.toml` har ren `0.3.0`.
   Kjør `py tools/release_gate.py`, `py tools/release_prepare.py --check`
   og `py tools/docs_layout.py --check` fra komplett repository.
2. Kjør full `test.bat` med sluttversjonen og kontroller at
   `docs/test-results/v0.3.0.md` er generert med faktiske resultater.
   Ingen alpha-markører, testomgåelser eller etterfølgende patchscript.
3. Verifiser praktisk oppstart, eksisterende jobbliste/Work, gjenopptak,
   PUID-kopi med feil og nytt forsøk, A270/A280 uavhengig status,
   Indekskvitteringer og Applogg på Windows, særlig med nettverksdisk.
   Hoppede native Qt-tester er ikke praktisk akseptanse.
4. Releaseansvarlig committer, pusher, merger og tagger etter gjennomgått
   testutfall. Ved testfeil må rettelse og ny test skje før publisering.
