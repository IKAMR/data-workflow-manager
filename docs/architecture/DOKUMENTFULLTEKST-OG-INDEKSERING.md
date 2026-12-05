# Dokumentfulltekst og indeksklargjøring

## Formål og plassering

A53 utvider ordinært Innsyn med en separat, frivillig dokumentfulltekstindeks.
Metadataetterarbeidet i A52 beholdes. Dokumentfulltekst startes ikke ved åpning
av et uttrekk, ved vanlig metadataindeksering eller ved ordinær Noark-kontroll.
Bevart, portabel lesemodus har fortsatt ingen skrivehandling. Den nye indeksen
er en avledet, lokal arbeidsindeks, ikke en formell kontroll eller godkjenning,
ny normativ Noark-regel, AIP, mottakerfiltrert innsynspakke eller fulltekstserver.

### Anbefalt fremtidig arbeidsflyt (forslag, ikke registrerte deljobber i a53)

| Fase | Operasjon | Valg |
| --- | --- | --- |
| A100–A190 | Tekniske kontroller | Uendret |
| A200–A260 | Eksisterende evidens, rapporter og KS-utkast | Uendret |
| A270 (foreslått) | Klargjør metadataindekser til innsyn | Valgfri per uttrekk/kjøreprofil; A250-rapport og riktig XML |
| A280 (foreslått) | Klargjør dokumentfulltekst | Separat eksplisitt opt-in per uttrekk; gjenbruk A37, uavhengig av rot-XML-fulltekstindeksen |
| A900 | Eksisterende pakkeoperasjon, når valgt | Ikke automatisk utlevering eller inkludering av indeks |

A270/A280 er foreløpig reserverte forslag i denne dokumentasjonen, ikke nye
oppføringer i `workflow_dependencies_v022_a7`, operasjonsregister eller
kjøreprofiler. Den fremtidige integrasjonen må gå gjennom eksisterende API,
registrert operasjon, normal logg/PREMIS, avbrudd og fortsettelse, med egen
fremdrift og uendret teknisk kontrollutfall. A280 må kunne avbrytes uten å
ødelegge A250/A260, starte disse på nytt eller gjøre ferdig kontroll til
mislykket validering. Ingen gammel jobbliste eller hovedjobbcursor migreres i a53.

I a53 velger brukeren ett uttrekk i Innsyn eller i eksisterende «Legg til /
kjør deljobb på nytt»-dialog og åpner den separate dokumentindekseringsoppgaven.
Statusvinduet viser lagret kontrollpunkt, Start/Fortsett og Avbryt. Dette er en
individuell, eksplisitt etterarbeidshandling, ikke automatisk batchplanlegging.
Fra arbeidsjobbinnsyn uten aktiv jobbliste er samme handling tilgjengelig i
innsynsvinduet. Innlesing av den fysiske dokumentlisten alene ekstraherer ikke
tekst. Brukeren bekrefter før skriving og ekstraksjon.

## Separate indekser og omfang

| Indeks | Grunnlag | Rolle |
| --- | --- | --- |
| A37-objekter | Arkivstruktur.xml, eksisterende rapport-/kildebundet projeksjon | Hierarki, metadata, dokumentobjektreferanse |
| A52-rot-XML | Arkivstruktur, løpende/offentlig journal, endringslogg når de finnes | Skalarverdier og attributter, gjentatte/nøstede felt |
| A53-dokumentfulltekst | Fysiske filer i den entydige DOKUMENT/DOKUMENTER-mappen ved registrert XML | Dokumentinnhold, én treffrad per fysisk fil, med eksakt kobling til dokumentobjekt der den kan påvises |

A53 krever en ordinær Work-jobb, eksakt valgt depotrapport og A37-indeks,
rapportbundet arkivstruktur-SHA og registrert Source. Gjenbruk av tidligere
A37 er mulig. Ved manglende objektindeks kan brukeren uttrykkelig bygge den
før dokumentindeksen. Dokumentfulltekst avhenger ikke av Siegfried/PUID, nye
Noark-tester eller at alle fysiske filer har entydig XML-referanse. Det fysiske
inventaret kan avvike fra antall dokumentobjekter eller tidligere PRONOM-
inventarer. Ingen kobling ved likt filnavn, tittel eller antatt system-ID.

Søk viser lagret ekstrahert tekst, ikke original dokumentlayout eller en
påstand om kontrollert nåværende filinnhold. Ved dokumentåpning kontrolleres
aktuelle dokumentbytes mot indeksens SHA-256, deretter gjenbrukes A52s
strengere XML-/dokumentkopikontroll. Flere eksakte dokumentobjekter kan velges
av brukeren. Uten sikker kobling kan indeksert tekst leses, men originalfilen
åpnes ikke automatisk. A52s dokumentviser har fortsatt bare støtte for et
avgrenset sett PDF-, bilde- og tekstfiltyper; DOCX-innholdet kan leses som
indeksert tekst i a53 uten å starte Office.

## Filtyper og ressursgrenser i første implementasjon

- PDF: pypdf leser tekstlaget, uten OCR eller forsøk på å dekryptere filer.
- DOCX: ordlyd fra dokument, fot-/sluttnoter, topp-/bunntekster, uten å følge
  relasjoner, eksekvere makroer, pakke ut ZIP-medlemmer eller lese innebygde
  filer. Ikke komplett gjengivelse av skjema, tegninger, tabeller eller layout.
- TXT, CSV, TSV, LOG, XML, JSON, MD: leses som tekst (UTF-8/BOM, UTF-16 med
  BOM, kontrollert Windows-1252-reserve). XML/JSON i dokumenttilfanget er tekst,
  ikke ny XML-/Noark-validering.
- DOC, ODT, XLS/XLSX, PPT/PPTX, RTF, skannede bildeformater, arkivfiler og andre
  typer har ikke dokumentfulltekststøtte i a53. Filtypevalg er etter endelse,
  ikke en ny PRONOM-identifikasjon. Ikke støttet er ikke lik teknisk feil.

Grensene er foreløpige, eksplisitte utviklingsvalg: maks 500 000 oppføringer
(inkludert mapper under inventering), mappedybde 64, maks 128 MiB per dokument,
2 000 PDF-sider, 2 millioner ekstraherte tegn, 48 MiB ukomprimerte utvalgte
DOCX-XML-deler, 45 sekunder per tekstprosess og overvåket RSS-grense 768 MiB.
SQLite FTS5 og allerede deklarerte lxml, pypdf og psutil brukes; ingen ny
installasjonsavhengighet. Ved manglende avhengighet vises eksplisitt feil før
indeksen startes. Ingen automatisk OCR eller dokumenttypekonvertering. Store
filer, kryptert innhold, tomt tekstlag, parserfeil, timeout, avgrenset tekst og
blokkerte stier er separate statuser. Grensene er ikke brukerinnstillinger
ennå. Timeout og andre terminale utelatelser prøves ikke automatisk på nytt
ved Fortsett. Avbrutt, uferdig fil derimot blir ventende og behandles på nytt.

## Lagring, kontrollpunkt og integritet

`app/document_index_v027_a53.py` lagrer i
`noark5_evidence/insight_document_text_v027_a53/<sha256-identitet>.sqlite`.
Identiteten inkluderer modell/ekstraksjonspolicy, Work-jobb-UID, eksakt rapport
og XML, A37-databasehash, eksplisitt Source-rot og dokumentinventarets
relative stier og filsignaturer (størrelse, mtime, dev, inode, ctime).
Flyttede eller endrede inventarer får ny indeksidentitet; tidligere database
overskrives ikke. Den aktuelle filens SHA-256 beregnes ved lesing. Dette er
ikke en kryptografisk reattestering av alle dokumentfiler før hvert søk;
inventarsignaturen er operativ endringsdeteksjon, ikke bevis på ekthet.

- Én fysisk fil eller blokkert oppføring per inventarrad; blokkert mappe er
  ikke antall ukjente filer inni den. Ingen traversering gjennom lenker,
  junctions, reserved names eller utrygge stier.
- SQLite FTS5 lagrer tekst; filstatus, hash, teksttegn, varighet og årsak
  lagres sammen med filen. Hver ferdig behandlet fil har én atomisk transaksjon
  med både tekst og status. Inndata og kontrollpunkt verifiseres ved Fortsett.
- Ved brukeravbrudd beholdes fullførte transaksjoner. Under ekstraksjon stoppes
  og ventes tekstprosessen inn; aktuell fil forblir ventende. Under nettverks-
  I/O kan en pågående blokklesing måtte returnere før avbrudd registreres.
- Per-Work OS-lås hindrer to skrivere. Ved prosesskrasj frigis låsen av OS;
  lagret `running` behandles som fortsettbar. SQLite rollback-journal
  gjenopprettes ved eksplisitt Fortsett, ikke ved lesing. Søk bruker read-only
  tilkobling uten endringer av indeks. Ingen søk mot en uavklart journal.
- Fullført betyr alle inventaroppføringer behandlet/klassifisert, ikke at alle
  har søkbar tekst. Søk i en stoppet indeks er mulig og merkes delvis.
- Original Source, rapport, A37-indeks, `.n5jobs`, teknisk kjørestatus,
  vurderingsregistre og historiske resultater skal ikke endres.

Søk er ordsøk (alle angitte ord) eller eksakt ordfrase, ikke vilkårlig
FTS-syntaks fra bruker. Unicode61 med diakritikkbevaring. Treff er dokumenter,
ikke antall ordforekomster. Treffutdrag og tekstvisning er lokal, ren tekst.
Ingen skjulte nettverksoppslag eller dokumentfulltekstekstraksjon ved søk.
Den aktive arbeidsindeksen er ikke et signert/pakket bevaringsmanifest.
Portabel fulltekstlesing, revisjonsvalg av gamle dokumentindekser og
mottakerfiltrert eksport er egne fremtidige akseptanseporter.

## Løpende status og kapasitet

Statusvinduet viser behandlet/total, antall med søkbar tekst, avgrenset tekst,
ventende, ikke støttede, tomme, krypterte, for store, feil, timeout og sperrede
oppføringer; aktuell fil; brukt aktiv tid; fysiske byte, leste byte,
ekstraherte tegn og hoveddatabasens størrelse. Inventering og SQLite-
kontrollpunkt gir egen faseindikasjon når ferdige tall ikke er kjent.
Status beholdes per indeksrevisjon. Diskreserve kontrolleres før lesing og
skriving; midlertidige filer og journal kan kreve ekstra plass utover målt
SQLite-størrelse. Aktiv tid omfatter behandlingsfasen, ikke ventetiden mens
oppgaven er stoppet. Ved brå prosessavslutning kan tidsmålingen siden siste
kontrollpunkt gå tapt. Ingen falsk ETA fra metadataindeksering.

Praktisk a52-fix1-måling på brukerens tre 1525-uttrekk (2026-12-04):

| Jobb | A37-objekter | Rot-XML-felt | A37 MiB | Rot-XML MiB | Klargjøring s |
| --- | ---: | ---: | ---: | ---: | ---: |
| JOB-001 | 2368 | 65793 | 3,54 | 6,39 | 0,93 |
| JOB-002 | 2895 | 74618 | 4,47 | 7,21 | 0,71 |
| JOB-003 | 11694 | 297951 | 18,42 | 28,17 | 1,66 |
| Sum | 16957 | 438362 | 26,43 | 41,77 | 3,30 |

JOB-003 gjenbrukte A37; tiden er derfor ikke ny fullbygging for alle tre.
Tallene gjelder metadata, ikke dokumentfulltekst. Mål reell dokumentindeks på
JOB-001 først; forskjell i tekstlag, format og filstørrelser gjør ekstrapolering
fra XML eller dokumentantall alene misvisende. Én overvåket prosess per fil
gir avbrudd og begrensning, men har oppstarts-/transaksjonsoverhead. Mål faktisk
Windows-/disk-/nettverksytelse før flerprosessoptimalisering, OCR eller store
uttrekk. Originalfiler leses i lokale, avgrensede midlertidige kopier; normal
avslutning rydder kopien. Hard prosesskrasj kan etterlate midlertidige filer.
Tekstindeksen og lokale kopier kan inneholde skjermede opplysninger og må
beskyttes som kilden; prosessovervåking er ikke en sikkerhetssandbox. Ingen
automatisk deling eller kopiering til bevaring/AIP. Se også
[portabelt innsyn og bevaring](PORTABELT-INNSYN-OG-BEVARING.md).

## Akseptanse og videre arbeid

1. Åpne JOB-001 fra aktiv jobbliste; kontrollér at dokumentoppgaven står som
   ikke startet før eksplisitt valg. Ingen ny Noark-kjøring.
2. Start, se løpende teller og aktuell fil, avbryt mens det fortsatt er
   ventende oppføringer. Les lagret tekst, søk i delvis indeks.
3. Lukk DWM, start på nytt, åpne samme jobb. Fortsett fra lagret kontrollpunkt;
   tidligere fullførte dokumenter skal ikke ekstraheres på nytt.
4. Kontroller dekning/utelatelser og at 100 prosent behandlet ikke betyr 100
   prosent søkbar tekst. Test faktisk dokumentkobling og åpning av støttet fil.
5. Test ved større dokumentinventar, avbrutt langsom fil og krasj, endret
   inventar, reell diskplass, Windows-path aliases og nettverkslagring.
6. Integrer senere eksplisitte A270/A280 i normal kjøreprofil og samlet
   Kjøredetaljer etter kontrollert test av runner-/logg-/checkpointkontrakt.
   Deretter vurder større formatdekning, OCR, konfigurerbare grenser,
   eventuell retry av terminale feil og separat bevaringsmanifest.

Kode: `app/document_text_v027_a53.py`, `app/document_index_v027_a53.py`,
`gui_qt/document_index_v027_a53.py` og A52s eksisterende Innsyn-/etterarbeids-
ruter. Tester: `test_v027_a53_document_index.py`,
`test_v027_a53_document_gui.py`. Ny milepæl er a53; tidligere planlagt
GUI-konsolidering flyttes til a54, release-kandidat til a55.
