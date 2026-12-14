# DWM custom_work – avgrenset arbeidsmateriale i Work

DWM bruker jobbens godkjente **Work** som rot for avledet appstyrt arbeidsmateriale.
Dette er et tillegg til det mottatte arkivuttrekket, ikke en endring av Source.
En depotstruktur kan for eksempel ha `content/` for originalt SIP-innhold og
`repository_operations/dwm2/a03/` som jobbens Work. DWM må **ikke** kreve
akkurat disse mappenavnene på andre depot.

```text
<godkjent jobb-Work>/
  job.json
  noark5_evidence/
  noark5_reports/
  custom_work/
    xml_extracts/
      XML-<uuid>/
        extract.xml
        manifest.json
    document_samples/       (framtidig, ikke opprettet nå)
    format_investigations/   (framtidig, ikke opprettet nå)
    conversions/            (framtidig, ikke opprettet nå)
```

## Gjeldende funksjon: XML-eksport

Brukeren kan eksportere et valgt metadatafelt eller den komplette, undersøkte
kontekstseksjonen. Eksporten oppretter en unik mappe med selvstendig XML-fil
og manifest under `custom_work/xml_extracts/`. DWM endrer aldri originalen,
og eksporten foregår ikke hvis Work ikke kan verifiseres. En avkortet seksjon
kan ikke merkes som fullstendig eksport. Eksportfilens SHA-256 er identitet
for arbeidskopien, ikke for hele Source-filen. De serialiserte fragmentene er
selvstendige XML-elementer, ikke byte-for-byte kopier av kildens filområder.

## Senere dokumentarbeid

Arbeidskopier av valgte dokumenter, alternative formater og konverteringer skal
få egne arbeidsoppgave-ID-er og manifester med kildehenvisning og checksums.
Slikt materiale kan være sensitivt og forblir i Work inntil en eksplisitt
arkivfaglig beslutning er tatt. Dette er ikke implementert i a8.1.

## Pakking

Det normale er å supplere uttrekket med kontroll, vurderinger og arbeidskopier.
Endring eller ny pakking av TAR, utpakket TAR eller DIAS-pakke gjøres bare
som særskilt, brukerinitiert og dokumentert arbeidsflyt. Det er ikke en side-
effekt av XML-eksport eller annen ordinær resultatvisning.


## Fysisk arbeidsområde og verifisert overføring (a25)

Dette er en separat, eksplisitt operasjon, ikke dokumentkonvertering,
mottak, PUID-kopiering eller endring av jobbsteg. Tilgjengelig på
Start/Arbeidsområde og i Eksisterende jobber (Enkel/Avansert).
A14 og a24s portabilitetsfunksjoner beholdes for jobb og diskmapping.

1. Velg kilde, eksisterende fysisk målforelder (eventuelt registrert
   arbeidsområde), rolle og lagringsprofil. Utvalg kan være hele kilden
   eller valgte direkte filer/mapper med underinnhold.
2. Forhåndskontroll hasher valgte filer og måler bytes/ledig plass uten
   å opprette mål. Frosset JSONL-manifest og SQLite-leseindeks i brukerens
   lokale `physical-transfers/transfer-<uuid>`. Avvist plan eller avbrutt
   forhåndskontroll etter opprettet planmappe beholder lokal planlogg.
3. Start er et nytt eksplisitt valg. Identitet for kilde-/målforelder,
   kilde/mål-overlapp også via sammefil/alias, beskyttede jobbroter,
   reparse-punkt og kapasitet (konservativ reserve 64 MiB) kontrolleres.
   Manglende entydig mappeidentitet sperrer operasjonen.
4. Auto bruker Python for små filer og Robocopy på Windows for filer
   fra 64 MiB; motor kan velges. Robocopy kopierer én eksakt fil til
   privat staging med /Z og begrenset retry; ingen /MIR, /MOVE, /PURGE
   eller /L. Returkoder 0–7 er ikke bevis på integritet; 8+ er feil.
   Se [Microsoft Robocopy](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/robocopy).
5. SHA-256 og filstørrelse kontrolleres mot det frosne manifestet før
   publisering og SHA-256 etterpå. Ingen eksisterende publisert fil
   overskrives. Enkeltfilfeil logges; fortsett neste fil. Ved neste
   forsøk verifiseres allerede publiserte filer og bare ikke publiserte filer kopieres; en avvikende publisert fil
   røres ikke. Sluttkontroll av hele det valgte inventaret og nytt
   hashpass på kilde og mål. Nytt innhold i valgt kildesett gir ikke
   verifisert resultat. Nye planer får nytt mål.
6. Hvert forsøk har eget ID, lokal logg og sammendrag med status
   verified/partial/cancelled/failed. Mål får separat manifest,
   forsøkslogg, evt. Robocopy-logg og PREMIS-snapshot. Lokal logg er
   autoritativ om mål er frakoblet. Kontekstlogg bruker forsøks-ID.
   Eksplisitt koblet jobb krever identisk Source, varig job_uid og
   eksisterende identisk Work; loggkopi i `custom_work/transfers`
   og ordinær operasjonshistorikk, uten endring av jobbens status.

Avgrensning: verifikasjon gjelder ordinær filbytestrøm og relatert
inventar, ikke full filsystemreplikering, ACL, ADS, elektronisk signatur,
antivirus eller bevaringsgodkjenning. Ikke en atomisk snapshot av en aktivt
endret kilde; stopp endringer under overføring. Ingen automatisk sletting,
overskriving, flytting eller endring av Source. Operasjonen er ikke et
generelt backup-/restoreverktøy. POSIX publisering bruker eksklusiv hardlink
og deretter unlink av privat staging; filsystemer uten denne støtten
avvises. Etter krasj i denne korte fasen kan manuell kontroll kreves.
Windows-langsti, /Z-gjenopptakelse, SMB/ekstern disk og full Qt-flyt må
verifiseres praktisk. Katalog og plan er klientlokale, ingen automatisk
migrering av gamle stier eller gjenopptak på annen klient uten verifisering.
