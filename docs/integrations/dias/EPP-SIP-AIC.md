# KDRS / ESSArch Preservation Platform – DIAS SIP/AIC

## Kontrakt og avgrensning

Fra v0.3.3-a1 er ET-Producer referanse for EPP-pakking, SIARD Workflow Manager
(SWM) supplerende referanse. ETP (ESSArch Tools for Producer) produserer
SIP; ETA (Tools for Archivist) organiserer mottak/overføring i AIC.
ET-Producer og SWM kombinerer disse to stadiene. DWM gjør det samme.
SIP som er klar til overføring er ikke automatisk en innskrevet AIP-0.
Bare EPP-ingest og depotets beslutninger verifiserer denne statusen.
Behold eksisterende 47-feltmodell og Arkade-tilpassede METS-eksporter;
denne profilen erstatter ikke dem. Dette er ingen ny Noark-kravtolkning.

```text
AIC-UUID/
  info.xml
  IP-UUID/
    log.xml
    administrative_metadata/repository_operations/
    descriptive_metadata/
    content/IP-UUID.tar
      [IP-UUID]/
        content/
        descriptive_metadata/
        administrative_metadata/
          repository_operations/
          DIAS_PREMIS.xsd
          premis.xml
        log.xml
        mets.xsd
        mets.xml
```

Felles motor: `dias_package.py` (eksisterende Noark 5-operasjon og ny
`create_standalone_package`), `dias_epp.py` (XML og verifiering).
Eksplisitt valgt content-mappe skal allerede være ferdig arkivversjon.
Metadata-mappene er valgfrie; alle filer beholder plassering og bytes.
Ingen automatisk ekstrahering av SIARD metadata eller gjetting av ekstern
LOB-mappe. Legg alle nødvendige filer med relative stier i content.
Metadata fra tidligere prosesser kan legges med eksplisitt, men genererte
navn er reserverte. Eksisterende premis.xml kan legges i en særskilt
proveniens/rapportmappe før valg, etter faglig beslutning; aldri overskriv
opprinnelig metadata. Eksisterende Noark 5-tilleggsfiler og mapper virker
via samme motor. Samme kildemateriale kan pakkes på nytt som ny AIC/IP;
dette er ikke automatisk ny generasjon av eksisterende AIC.

## METS

LOC namespace `http://www.loc.gov/METS/`, eARD profil
`http://xml.ra.se/METS/RA_METS_eARD.xml`, `OBJID=UUID:<IP>`,
`TYPE=SIP`, `RECORDSTATUS=NEW`. Ytre info.xml bruker samme header
som indre mets.xml. 16 felt: LABEL; ARCHIVIST organization + tre SOFTWARE
(system, versjon, type) i denne rekkefølgen; CREATOR organization;
PRODUCER organization/person/software; SUBMITTER organization/person;
IPOWNER organization; PRESERVATION organization; altRecordID
SUBMISSIONAGREEMENT, STARTDATE, ENDDATE. Dokument-ID info.xml/mets.xml.
Indre METS har PREMIS mdRef (SHA-256, SIZE, LOCTYPE URL) og fileSec over
alle øvrige filer unntatt METS selv, inklusive indre logg og XSD-er.
structMap har fptr for hver fil og PREMIS mdRef (ET-konvensjon).
Ytre info.xml peker på `file:<IP>.tar`, USE Datafile og structMap.
EPP 2.8 mottaksleser finner TAR rekursivt etter UUID, ikke nødvendigvis
bokstavelig relativ href; dette er profilspesifikt. Lager ikke egen
EPP-info.xsd fra det norske uttrekksinfo-skjemaet.

## PREMIS og logg

Namespace `http://arkivverket.no/standarder/PREMIS`, versjon 2.0.
Indre premis.xml inneholder pakkeobjekt med objectCharacteristics
(tar) og filobjekt per inventarfil, SHA-256/størrelse, lagringslokasjon
IP og strukturell is part of IP. METS og PREMIS selv utelates for å
unngå rekursive sjekksummer. DWM er reell digest-originator og
programvareagent, inkl. versjon. Produsentens uttrekksprogramvare
er et separat eksplisitt METS-felt.

Indre/ytre logg identifiserer IP-UUID; iptype SIP. Indre logg har
tom aic_object og relatedObjectIdentifierValue som i ET-Producer
sitt første (ETP) steg. Ytre logg har både aic_object=AIC-UUID og
is part of AIC, eventType 20000; indre eventType 10000.
Registrert DWM-brukernavn fryses ved eksplisitt pakkejobbstarter;
CLI uten registrert bruker benytter lokalt kontonavn. Numeriske koder
er ikke gyldige etter den generelle DIAS-PREMIS enum (Adjustment,
Disposal, Migration, Creation, Ingestion, Deletion). Behold kodene
i EPP-logg og valider etter separate semantiske regler. Ikke endre
arkivets ordinære PREMIS-schema for å få loggene til å validere.
Begge logger inneholder utfall, koblet IP og aktør. Tidsstempel bruker
aktuell lokal tidssone, ikke fast +02:00.

## Pinned XSD og offline verifikasjon

Uendrede skjemaer med opprinnelige merknader/opplysninger:

| Fil i dias_schemas | Kilde (Git blob) | SHA-256 |
| --- | --- | --- |
| mets.xsd | KDRS-SA/ET-producer src/template_files/mets.xsd, 57f75729daf7f24a69dcd09dbec7e18a420eb2bb | e94fa1f0a9fccda6ddcdf56a9361c058d32bc46d8b601d264d75fd43a9260a43 |
| DIAS_PREMIS.xsd | KDRS-SA/ET-producer src/template_files/DIAS_PREMIS.xsd, ddd0414f53377d934c74789379c972ba8446d940 (identisk i IKAMR Arkade og SWM) | 5131975b732ca285dbb4dfdafd85dde122eb384db3984e9aec2598057671e017 |
| xlink.xsd | IKAMR/arkade5 src/Arkivverket.Arkade.Core/ExternalModels/xsd/xlink.xsd, f55eb6dae160927069b929d288c0a5bf9855f40d (identisk i SWM) | f1f5bb6003165cdd8f6c1fcc32f8fd1f965e1681010f3b9806d9460bcffa8a3c |

METS/PREMIS inkluderes i TAR med originale navn; lokal XLink benyttes
som resolver for de opprinnelige HTTP-importene i XSD. Ingen nettverksoppslag.
`.gitattributes` sikrer bytes også ved Windows CRLF. Ved bevisst ny
skjemaversjon: gjennomgå kildediff og oppdater hash og profil med tester.
info.xml valideres mot ET-Producer METS-skjema – faktisk EPP-info.xsd
fra aktuell installasjon er ikke verifisert. Indre METS og PREMIS
valideres mot respektive skjema. `validate_epp_package` verifiserer
UUID, profil, referanser, størrelser, faktiske SHA-256, komplett
inventar, PREMIS-relasjoner, indre/ytre metadata og numeriske loggregler.
Metadata-XSD og den separate EPP-loggtesten er ulike kontroller.
Ikke hevde generell DIAS-normativ eller EPP-kompatibilitetssertifisering.

## Sikker publisering og ytelse

Inventar samles før TAR; bytes strømmes fra kildene i stedet for
mellomkopi. Dirs dedupliseres; tomme kataloger, IP-rot og
repository_operations beholdes. Sperrer kolliderende stier, utrygge
relative stier, særfiler, lenker/reparse-punkter, utdata inne i valgte
kildemapper og reserverte genererte filnavn. SHA-256-forskjell fra
hashing til faktisk TAR sperrer publisering. Private stagingfiler på
måldisk og endelig UUID-mappe ved rename etter komplett lokal kontroll;
ingen stille overskriving. Avbrudd sjekkes under I/O. Staging slettes
best effort. Utdatamappe skal ikke legges inne i kilde. Ved avbryt kan
tom eksplisitt valgt utdataforelder gjenstå. Pakking, sjekksum og
etterkontroll innebærer flere sekvensielle lesinger, men ikke flere
fullstendige payload-kopier. Minnet for inventar/XML er ikke ubegrenset:
praktisk storuttrekks-/nettverksdisk-/Windows-stiakseptanse gjenstår.

## UI og status

På Bevaring → Ny DIAS SIP/AIC-pakke – KDRS/EPP kan bruker velge
tre mapper eller en ferdig SIP-rot; en ny pakke er uavhengig av aktiv
Noark 5-jobb. Import av info.xml fyller kun de 16 feltene, ikke en
automatisk full METS-migrering. Bruker bekrefter alle input, destinasjon
og utførende før start. QThread har avbruddsforespørsel, synlig fase,
resultatsti, IP og SHA. Eksisterende jobbbundet GUI beholdes.
V0.3.3-a1 har ikke persistente selvstendige pakkeutkast eller
automatisk tidligere-Work-kobling; bruk eksplisitte mapper/import.

## Akseptanse

Automatisert: syntetiske testdata (inkl. Unicode/spesialtegn,
ekstern LOB-lignende mappe, tomme mapper, avvik, avbrudd, kildemutasjon,
METS/PREMIS, gjenbruk og Noark 5-regresjon). Privat referansedemo er
ikke del av Git. Full sluttbrukerakseptanse krever:
- full Windows test.bat og faktisk Qt; gjennomfør valg/avbrudd/gjenvalg
  med tidligere jobb valgt og uten jobb; behold Source/Work.
- Reell SWM-referanse i neste alpha; sjekk ekstern LOB, store uttrekk,
  filantall, rapporter, Windows/stier, versjon av metadata.
- Faktisk KDRS EPP testinnlasting og mottakskvittering, kontroll av
  AIC, AIP-0, aktører, periode, hendelser og utkopiert pakke.
- Avklar eventuelle ekstra 47-felt-mappinger og annen pakkeprofil;
  ikke anta at en Arkade strukturtest er EPP-ingest.

Kildekode: [ET-Producer](https://github.com/KDRS-SA/ET-producer),
[SWM](https://github.com/smult/SIARD-Workflow-Manager),
[IKAMR Arkade 5](https://github.com/IKAMR/arkade5),
[EPP 2.8 controlarea](https://github.com/ESSolutions/ESSArch_EPP/tree/2.8/ESSArch_EPP/controlarea).


## Virtuell pakkeplan fra a2

Ny selvstendig pakke og eksplisitt «fra valgt jobb» deler Qt-dialog
og motor. Payload-planen er en eksplisitt manifestliste av relative
TAR-stier, ordinære kildefiler og virtuelle mapper. Kun disse filene
inkluderes; ingen ny automatisk mappegjennomgang ved pakking. Planens
stat-snapshot (size, mtime_ns, inode, device) skal være uendret ved
oppstart, hashing og TAR-tilførsel. Dette er endringsdeteksjon, ikke
en tidligere fixity-attest. Motoren beregner og verifiserer SHA-256
på faktiske bytes som før. Fem reserverte metadatafiler genereres.
Kilde-/jobbliste endres ikke. Fast struktur kan ikke fjernes; manuell
flytting kan bryte interne referanser og krever eksplisitt valg.
Ekstern LOB-struktur må inkluderes riktig, separat SIARD-validering.
Mappeimport betyr enten mappen selv eller innholdet. Tree lazy
underkataloger; full inventarscan kan ta tid på store uttrekk.

Utkast v1 er JSON (UUID, metadata, jobbinding, absolutte referanser,
planens snapshots og mål); separat lokalt nytt filnavn, ingen overskriving
eller automatisk stasjonsbytte. Metadata fra info.xml/METS importeres i
16-feltprofilen; kilde-XML og øvrig 47-feltmodell endres ikke. Det er
ikke en ny jobbliste, full SHA-attest eller godkjent bevaringsplan.

SWM-forslag: original/konvertert SIARD, seks rapporttyper/depotrapporter,
CSV, logg, behandlings-PREMIS, SHA og prosjektfil; TXT foreslås som
beskrivende metadata og må kontrolleres. Alle forslag er uvalgte til
brukeren bekrefter; historiske kjøringer må avgrenses. DWM fra valgt jobb:
velg arkivversjon, gjeldende depotrapport og forslag fra report/wf/logs;
rapportversjon og loggomfang må bekreftes. Eksisterende eldre
jobbbundet GUI / extra_files beholdes. Unngå ukritisk felles flerjobblogg
jf. loggingkontrakten. Ingen automatisk omskriving av behandlings-PREMIS.

### Ekstern referansekontroll

`inspect_external_package` er separat fra streng
`validate_epp_package`. Rapportér manglende linkingAgentIdentifier,
manglende/avvikende vedlagte XSD og eksplisitte TAR-katalogentries som
profilvarsler; verifiser faktiske TAR/METS/PREMIS checksums, referanser,
XML mot pinned schemas, EPP-loggsemantikk fortsatt. Ikke godkjenn en
annen DIAS-profil eller EPP-ingest automatisk. SWM 1.5.6 eksempel
hadde 18 TAR-filer, 17 METS-referanser og 16 PREMIS-filobjekter,
alle digest-/størrelseskontroller OK; DWM med de samme 15 payloadfilene
har 20/19/18. Ekstern behandlings-PREMIS er separat og kan inneholde
proveniensavvik selv når pakkens integritet er korrekt.

Praktisk Windows/Qt, store reelle Noark-/SIARD-uttrekk og ingest i
test-EPP er krav til akseptanse, ikke erklært ferdig i a2.


## Direkte mappeimport og historikkvalg (a3)

Pakketre og motor bruker fortsatt samme frosne plan. «Importer
hovedmapper …» mapper én, to eller tre valgte kildekataloger direkte
til de faste hovedmappene, uavhengig av kildenes navn og plassering.
Eksisterende «Importer SIP-rot …» bruker upakket rot med content.
Valgfri eksplisitt utelatelse av tidligere reserverte pakke-XSD/PREMIS
gjelder kun reserverte filstier innenfor hovedmappene; de gamle
filene forblir uendret, ikke fremstilt som DWM-genererte. Tidligere
pakke-METS/logg i SIP-roten er ikke payload; original metadata kan
legges under særskilt evidenssti ved eksplisitt valg.

Dra lokale filer/mapper fra Utforsker til pakketreet. Kjente hovedmapper
går direkte til sine kanoniske mål, upakket SIP-rot gir de tre hovedmappene,
andre filer/mapper krever valgt målmappe. «Legg til mappe» kan også
beholde mappen selv som undermappe. Bevar alle relative stier/tomme mapper.
Hele flervalget avvises ved kollisjon, reparse eller utrygg sti; gjenbruk
bare nøyaktig samme kilde og uendret stat-snapshot. Ingen automatisk
utsletting eller omnavning. Etter valg kan filer fjernes/flyttes virtuelt.
Utdata og utkast må ligge utenfor kilder. Ferdig AIC/IP med UUID-TAR
sperres som payload: velg «Kontroller ekstern AIC» eller upakket
arbeidsgrunnlag; ingen automatisk utpakking i a3.

Manuell rolle (Originaluttrekk, Arkivversjon, Annen SIARD-versjon)
er en utkast-/GUI-opplysning, ikke bevist derivasjon eller METS/PREMIS-
endring. SWM-navn kan bare gi hint. Utkast v1 fra a2 leses uten rolle.

SWM-forslag kan bruke flat referanseplassering fra a2 eller
`administrative_metadata/repository_operations/swm/` med
`depotrapporter/` og intakt relativ struktur for PDF. Kjent DBPTK
Validation Report-header klassifiseres til
`repository_operations/dbptk/`, ikke descriptive_metadata; ukjente TXT
er kun forslag. Native SWM .sha256/.siardwf, behandlings-PREMIS og
rapporter beholdes byteidentiske.

«DWM-historikk …» er kildeuavhengig. Velg eksplisitt mottaksmappe,
uttrekkets repository_operations/snapshot, eller Work/transfer-forsøk.
Kandidater er uendrede eksisterende sourcefiler, ikke genererte
hendelser, med egne `repository_operations/dwm/ingest/` og
`dwm/transfer/`-mål. Felles fleruttrekks-ledger og manglende identitet
blokkeres i det automatiske forslaget. Vis manglende deler og registrert
status, aldri faglig godkjenning eller AV utført av DWM. Work-rapportvalg
fra jobb beholdes. Se [logging](../../LOGGING-PROVENANCE.md).
Organisering i undermapper er anvendelsesforslag, ikke nytt DIAS-krav.

Åpent: Windows native drag/slipp, skjerm/DPI, større trær og ekstern LOB,
pakking av reelt Noark-grunnlag, EPP-akseptanse og kontroll med Arkade 5.
