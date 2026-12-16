# DWM v0.2.7-a7 – kontrollnivåer, PUID-oversikt og kopihistorikk

## QA-11 – planlagt, underordnet workshop

Prosjekteiers forslag: valgfritt kopier inntil N (f.eks. 5) per
valgt formatgruppe/PUID; Unknown separat. Dokumenter valgt metode,
filidentitet, omfang, faktisk utvalg og kopiresultat i eksisterende
kopihistorikk; eventuell faglig stikkprøvevurdering er separat.
Videre valgfri underinndeling av Unknown per sikker normalisert
filendelse, inkl. uten endelse. Standard eksisterende kopistruktur
beholdes, ingen endring i originaler eller identifikasjon på grunnlag
av endelse. Ta med ved naturlig PUID-arbeid hvis avgrenset, ikke
prioriter foran QA-08/09. Se konsolidert backlog.

**Grunnlag:** `dev-0.2.7-alpha` etter committet v0.2.7-a6 (`1607221b06ad14d135e921c634412a631acce305`). A5-objektnavigasjon og a6-format-/kopimotor er bevart.

## 1. To innganger – samme kildegrunnlag

**A5: Objektnavigasjon** er fortsatt en kildeverifisert, sidevis inspektør for stikkprøver: Arkiv → Arkivdel → Mappe/Sak → Registrering/Journalpost. Den brukes for oppslag i faktiske XML-objekter, felter og kommentarer.

**A7: Noark 5-kontroller** er den kontrollorienterte inngangen. Direkte nivåvalg eller «← Forrige Noark-nivå» / «Neste Noark-nivå →» viser følgende sammenhengende rekke:

1. Arkiv
2. Arkivdel
3. Klassifikasjonssystem
4. Klasse
5. Mappe/Sak
6. Registrering/Journalpost
7. Dokumentbeskrivelse
8. Dokumentobjekt
9. Dokumentfil/Filformat

**Nivå 1–8 er fremdeles navigasjonsskall i denne kontrollvisningen**, ikke påstander om at alle normative Noark 5-krav er implementert der. A5 er tilgjengelig fra disse skallene. Fullstendig kravdekning per nivå bygges videre på eksisterende XSD/XPath/KDRS/Arkade-evidens, ikke nye «OK»-statuser.

## 2. Operativt dokumentnivå i a7

Standardvisningen på Dokumentfil/Filformat er **PUID-grupper**, ikke 100 enkeltfiler med en gang. En rad per PUID viser:

| Felt | Betydning |
|---|---|
| Velg | Avkryssing av PUID for filter og kopiering; samkjørt med venstre liste |
| PUID | Dokumentert PRONOM-ID, eller eksplisitt uidentifisert/flertydig/feil |
| Kategori | Overordnet menneskelesbar gruppe (PDF, Bilde, XML, Kontor, Lyd, Video osv.) |
| MIME-gruppe | **Veiledende** fellesgruppe fra dokumentert formatnavn, ikke verifisert MIME for hver fil |
| Filformat | Siegfried-formatnavn fra lagret Work-evidens |
| Filer | Antall individuelle oppføringer under valgt omfang |
| Kopier | Sum registrerte filkopieringer fra a7; gjentatte kopieringer telles på nytt |
| Eksporter | Antall registrerte, fullførte kopieringsjobber som omfatter denne PUID-en |
| Faglig vurdering | Historisert vurdering fra eksisterende `depot_annotations.json`, ikke automatisk depotgodkjenning |

Bruk **dobbeltklikk på PUID** eller «↓ Vis filer for valgt PUID» for å åpne detaljlisten med de faktiske filene og kopieringsstatus per fil. «↑ Til PUID-grupper» går tilbake. Filetterne vises sidevis (100 om gangen), med nøkkelbasert sidebytte via indeksert `id` fremfor store SQL `OFFSET`.

Velg omfang **hele uttrekket eller en arkivdel**. Arkivdelantall baseres bare på entydig, kildeverifisert XML-kobling; manglende koblinger er ikke nullfunksjon eller bevis på at ingen dokumenter finnes. Søkeord og valgte PUID-er avgrenser visningen. Kopiering er fortsatt eksplisitt brukerhandling, aldri automatisk av et filterbytte.

### Formatvurdering

A7 gjenbruker Setup-innstillingen for Nasjonalarkivets daterte liste eller historisk Arkade RAF, og a6-funksjonene for faglige kommentarer: akseptert, avvik, avklaring, merknad, spørsmål og oppfølging. Valgt PUID og faglig vurdering er uavhengig av identifisering. Fravær fra Nasjonalarkivets liste er «til avklaring», ikke automatisk ugyldig format.

## 3. Varig kopihistorikk – skilt fra originalkildene

Etter at a6-kopimotoren har verifisert og publisert et komplett outputområde, registrerer a7 fullført eksport i:

`<Work>/noark5_evidence/document_copy_history_v027_a7.sqlite`

Tre tabeller er adskilt:

- `exports`: tidspunkt, Work-jobbens varige identitet, valgt Siegfried-kjøring, rapportrevisjon, outputområde, filmanifestets SHA-256, layout, arkivdelomfang og totalt antall.
- `export_groups`: antall filer per PUID og eksport for rask oversikt uten gjennomlesing av millioner av filrader.
- `copied_files`: én rad per faktisk kopiert fil, med original relativ filsti, PUID, arkivdel når dokumentert, kopihash og utsti. Indeks støtter oppslag for *bare* de 100 viste filene.

Alle filposter registreres i **én SQLite-transaksjon**, slik at en feil ikke gir delvis registrert eksport. Eksport av samme resultat/manifestsjekksum kan registreres på nytt uten duplikat. Målområdet inneholder fortsatt a6-originalene `sammendrag.json` og `kopimanifest.jsonl` med SHA-256; de endres ikke av historikkføringen.

**Kopieringsstatus er en historisk hendelse, ikke en garanti for at mottakeren fortsatt har filene.** Historikk viser bare a7-eksporter – eldre a6-kopier importeres ikke automatisk. En eventuell senere revisjonskontroll av eksportmappe må være eksplisitt.

Hvis kopieringen lykkes, men journalen i Work ikke kan oppdateres, gis en synlig advarsel **med outputstien**. Verifiserte, ferdige kopier skal ikke feilaktig omtales som bortfalt. `Source`, opprinnelig depotrapport og A6-dokumentregister endres ikke.

## 4. Store uttrekk – strategi for 10 000 til over 1 000 000 filer

| Størrelse | Lesing og GUI | Kopiering |
|---|---|---|
| 10 000 filer | PUID-grupper og 100 filrader per side | Standard kopiering etter PUID, valgfri flat struktur |
| 50 000–100 000 | SQLite-indeksert PUID-leser; ingen full filtabell i GUI | Strømmende kontroll, SHA-256 for hver kopi og fullført manifest |
| 1 000 000+ | PUID-tall fra a6-indeksens allerede beregnede `by_puid`; bare én formatprøve per PUID; indeksbaserte filsider via `(puid,id)` | Strømmende kopimotor, separat outputområde og journal som behandler manifestet linje for linje; diskplass og kopieringstid blir viktige |

**Syntetisk 1 000 000-raders backendkontroll** (lokal Linux-container, ikke GUI eller nettverksdisk): 5 PUID-grupper, 1 000 000 oppføringer, 100 rader lest fra omtrent posisjon 990 000. Observasjon: PUID-oversikt ca. 0,002 s, nøkkelbasert filside ca. 0,002 s etter klargjort SQLite-indeks; maksimum prosessminne ca. 107 MB. Dette er en teknisk røykprøve, **ikke en garanti** om ytelse på Windows/nettverkslager, ved XML-kobling, fritekstsøk eller faktisk kopiering.

**Gjenstående skaleringsgrenser:** a6 oppretter fortsatt en kontrollert komplett indeks ved første gangs lesing, som kan ta betydelig tid for 1M filer. Fritekstsøk gjennom `instr(search,...)` kan være tregt når svært mange rader må skannes, og a6 sin navnekollisjonskontroll ved selve kopieringen holder et voksende sett med filnavn. Disse delene bør stresstestes og eventuelt erstattes med diskbaserte indekser ved svært store kopieringsutvalg. Den a7-implementerte PUID-oversikten og keyset-pagineringen skalerer uavhengig av disse begrensningene. Det er derfor ikke korrekt å love at millionfil-kopiering eller alt søk er ferdig ytelsesverifisert.

## 5. Operatørtest i Windows

1. Pakk ut deltaen på `dev-0.2.7-alpha` over committet a6.
2. Kjør `py -m unittest discover -s tests -p "test_v027_a7_format_overview.py" -v` og `test.bat`.
3. Åpne et syntetisk testuttrekk → Analyse → Noark 5-kontroller. Se at **PUID-grupper vises først**, med MIME-gruppe, antall og vurdering. Test forrige/neste Noark-nivå og direkte nivåvalg.
4. Velg én PUID og gå ned til filvisningen. Gå opp igjen; test tekstfilter og avkryssing.
5. Kopier et **lite, eksplisitt valgt** PUID-utvalg til en separat mappe. Sjekk manifest/sjekksummer, og deretter PUID-kopitall, filmerker og «Kopihistorikk…».
6. Gjenta samme kopiering til nytt outputområde: hendelsestallet øker, originalfilene og rapportene endres ikke. Arkivdeltilordning og kopitall skal ikke låne resultater fra andre arkivdeler.

**Ikke inkludert:** komplett kravbasert testregister på alle ni nivåer, tvungen automatisk XML-kobling, revisjon av eksterne kopier som er flyttet etter eksport, import av a6-historikk, og produksjonstest med faktiske millioner av kopierte filer.


## Videreføring fra v0.3.0-a8 til a12

- Én inngang til PUID-/filutkopiering fra Dokumenter og filformater i Analyse
  (a9); redundant snarvei er fjernet. Endelig knappetekst og helhetlig layout
  vurderes senere. En markert rad er ikke det samme som et avkrysset kopivalg.
- A10 foreslår `output_dwm` ved uttrekksroten, normalt på nivået over
  `repository_operations`, ellers en søskenmappe ved registrert Source.
  Forslaget opprettes først etter bekreftelse og ny sikkerhetskontroll.
  Eksisterende valgt målmappe beholdes; annet område kan velges. Mål skal
  være adskilt fra Source og Work; ingen lenke-/overlappingsomgåelse.
- A11 innførte målbar kopieringsfremdrift. A12 plasserer den øverst, også
  i MIN/MAX, med fase, fremdriftslinje og fargede felt for antall,
  medgått tid og status. Skill klargjøring, kopiering/SHA-256-verifikasjon,
  ferdigstilling av manifest og registrering i Work. Bruk ubestemt fremdrift
  når total eller avsluttende operasjon er ukjent. 100 % filer betyr ikke
  ferdig journal; historikkfeil vises separat fra vellykket kopiering.
- A12 samler navigasjon mellom gruppe- og filnivå i én knapp
  («Vis enkeltfiler» / «Vis formatoversikt») på verktøyraden.
  Valgte grupper skal beholdes ved tilbakekomst. Praktisk Qt-test gjenstår.
- PUID-kopiering omfatter hele avkrysset gruppe i valgt omfang, ikke bare
  synlig side eller markert rad. Bekreft antall, grupper og mål tydelig;
  videre GUI-arbeid skal redusere risiko for å få med utilsiktede grupper.
- En kopiert ZIP kan undersøkes separat; innholdet i ZIP er ikke automatisk
  nye dokumentobjekter eller formatgodkjent. Source pakkes ikke om.
- Supplerende `tmp/`- og `fil/`-grupper kan kopieres fra a12-registerdialogen;
  opprinnelig PUID forblir uidentifisert og tilleggsklassifisering følger
  manifestet. Se [formatklassifisering](NOARK5-KONTROLLNIVAER-OG-FILFORMATER.md)
  for fremtidig manuell tildeling av offisiell PUID og integrert opptelling.


### Supplert formatoversikt (a13)

Velg Supplert formatoversikt på handlingsraden i PUID-vinduet.
Original og supplert opptelling kan avstemmes i samme tabell; original
UNKNOWN forblir uendret som maskinevidens. Åpne supplerende gruppe for
filvisning eller eksport av nettopp tilordnede filer. Ordinær kopiering
fra originalvisningen beholder sitt tidligere omfang. Kopimanifestet
registrerer original PUID og supplerende identitet/metode/versjon.
Tidligere kopihistorikk omskrives ikke. Effektiv samlet gruppeeksport,
kopihistorikk og øvrige rapporter følges opp separat.


### Atomisk publisering ved Windows-lås (v0.3.0-a34)

- Ved WinError 5, 32 eller 33 forsøkes samme ferdigverifiserte
  stagingmappe publisert igjen med avgrenset ventetid. Ingen ny kopiering,
  overskriving eller svekket SHA-256-kontroll. Sjekk mål og avbrudd før
  hvert forsøk; GUI-kopiloggen registrerer publish_retry.
- Ved varig feil eller avbrudd publiseres ikke resultatet. Regresjoner
  dekker midlertidig og varig lås, avbrudd og konkurrerende målmappe.

### Robust PUID-kopiering og operasjonslogg (a15)

- Original UNKNOWN kan eksporteres direkte; lokal eller felles
  tilleggsklassifisering er ikke en forutsetning. Ikke konstruer en
  PRONOM-ID fra filendelse. En manuell tilordning endrer ikke kildeevidensen.
- GUI-kopiering fortsetter ved filvis I/O-, identitets- eller
  integritetsavvik. Feilede filer forsøkes én gang på nytt etter første
  passering. Ingen kontroll svekkes eller overstyres; ved global
  kilde-/indeks-/evidensfeil eller avbrudd publiseres ikke en ufullført
  stagingmappe. Det tidligere strenge programgrensesnittet beholdes.
- Etter identitets- og målsikkerhetskontroll opprettes
  `DWM-filutvalg-<id>-kopilogg.jsonl` direkte i valgt output, utenfor
  staging. Loggen viser tidspunkt i UTC, jobb/kildekjøring, utvalg,
  relativ filsti, PUID, forsøk, fase, forventet/faktisk størrelse og
  mtime i nanosekunder når tilgjengelig, feiltype/OS-feilkode,
  og SHA-256 der tilgjengelig. Publisering og registrering av historikk
  logges. Ved avbrudd eller senere global feil beholdes loggen.
  Dersom selve kildeidentiteten eller sikkert output ikke kan etableres,
  brukes eksisterende feilvisning; ingen logg skrives til utrygt område.
- Filens størrelse og endringstid må samsvare med inventaret; en
  endret mtime alene er ikke bevis for endret innhold. Kopi og
  kilde-/målverifikasjon med SHA-256 beholdes, også ved nytt forsøk.
  Gjennomgå eventuell reell endring separat før ny inventering.
- `kopimanifest.jsonl` inneholder kun verifiserte kopier;
  `kopifeil.jsonl` inneholder endelige filfeil. `sammendrag.json`
  oppgir ønsket, kopiert, feilet, status og manifest-hasher. Ved null
  kopierte publiseres rapportene, men ingen kopi-kvittering i Work.
  Ved delvis fullført registreres kun de verifiserte kopiene.
- Sluttvisning viser kopiert/ønsket/feilet, feileksempler og
  åpning av kopilogg og feilliste. Operatøren må kontrollere feillisten.
  Loggene kan inneholde lokale stier og identiteter og skal håndteres
  som lokal arbeidsdokumentasjon, ikke legges i Git.
- Automatiserte syntetiske tester dekker UNKNOWN, mtime-avvik,
  låst fil, nytt forsøk, avbrudd, global evidensfeil, delvis historikk
  og null vellykkede filer. Praktisk Windows-/nettverksdisk-akseptanse
  gjenstår; ingen konkret produksjonsfil er undersøkt av utvikleren.

## a16 – forsøkshistorikk, retry og profilbasert mål

Etter første passering gjentas feilede filer én gang automatisk. Dersom
feil gjenstår, viser sluttdialogen antall ønsket/verifisert/feilet,
forhåndsvisning av inntil ti feil, full JSONL-feilliste, kopilogg og
knapp «Prøv bare feilede filer på nytt». Det nye forsøket får egen
outputmappe og referanse til det tidligere forsøket; tidligere verifiserte
filer kopieres ikke på nytt. Feilliste, jobbidentitet og inventarevidens
kontrolleres før retry. Endret kilde, låst eller manglende fil kan fortsatt
feile; ingen tvungen godkjenning eller endring av original PUID.

Kopihistorikk i Work skiller operasjonsforsøk (også null vellykkede) fra
verifiserte kopier. Bruker kan åpne målmappe, manifest, kopilogg og
feilliste fra valgt rad. Eldre historikk kan mangle detaljer. Tidlige
fatale feil før publisering kan ha separat audit-logg uten historikkrad.
Kun verifiserte kopier inngår i kopitellerne.

IKAMR-profil foreslår content/dokument_kopi når dette ligger utenfor
faktisk Source og Work. Flate eller tvetydige strukturer får trygg,
eksplisitt målvelger; øvrige profiler beholder eksisterende forslag med
mindre egen relativ kopisti er definert. Kanonisk dokumentinventar
og Source berøres ikke. Arkivversjoner og AIP-pakking av avledede
dokumenter er en egen beslutning.

MAX-visningen tilpasser venstre/høyre sidepanel til vinduet og lar
midttabellen bruke hoveddelen av bredden. Manuelle justeringer beholdes
i samme vindu. Windows/DPI og praktisk feilsituasjon skal fortsatt testes.
