# DWM – Noark 5-kontrollnivåer og dokumentfiler

## QA-11 – senere Unknown-analysator (plan 2026-12-16)

Suppler Siegfried med DWM egne innholdsbaserte, avgrensede og
versjonerte regler, f.eks. gjenkjenne HTML med innledende tekstlinjer.
Dette er et klassifiseringsforslag med kilde, regel-ID, begrunnelse og
treffgrunnlag; ingen endring i rå PRONOM-evidens, ingen påstand om
validitet alene ved treff. Gjenbruk eksisterende manuell klassifisering,
lokalt `tmp/nnn` og godkjent felles `fil/nnn` i DAKM.
Endelse alene er ikke identifikasjon. Utvikles etter workshopkritisk
vurderings- og rapportintegrasjon. Se QA-11 i backlog.

**Kodegrunnlag:** `dev-0.2.7-alpha` med fullført `v0.2.7-a5-fix2`.

## Mål og to innganger

DWM skal bevare **to forskjellige, komplementære måter** å arbeide med Noark 5-uttrekk på.

1. **Objektvisning / stikkprøver (a5):** velg arkiv, arkivdel, mappe/sak og registrering/journalpost, og undersøk kildeobjekter, deres metadata, avleveringsfunn og kommentarer. Opprinnelig Source berøres ikke.
2. **Kontrollorientert visning (a6):** velg overordnet omfang, status og hvilket Noark-nivå du vil undersøke, **uten å gå gjennom alle mellomliggende nivåer**. Dokumentfil/filformat er første fullt operative seksjon. Den samme arbeidsflaten skal senere samle krav, tester og avvik på de andre nivåene.

## Direkte nivåvelger

Nivåer i kontrollrekkefølge:

| Nivå | Status |
| --- | --- |
| Arkiv | Direkte nivåvalg etablert. Detaljer/stikkprøver via a5. Full testmatrise per nivå gjenstår. |
| Arkivdel | Direkte nivåvalg etablert, valg av arkivdel tilgjengelig; full testmatrise gjenstår. |
| Klassifikasjonssystem | Skall etablert; full kilde- og testprojeksjon gjenstår. |
| Klasse | Skall etablert; full kilde- og testprojeksjon gjenstår. |
| Mappe / Sak | Skall etablert; eksisterende a5-inspeksjon tilgjengelig. |
| Registrering / Journalpost | Skall etablert; eksisterende a5-inspeksjon tilgjengelig. |
| Dokumentbeskrivelse | Nivåvalg, sammenstilling med dokumentfiler der XML-kobling er entydig. **Ikke** komplett dokumentbeskrivelsesregister. |
| Dokumentobjekt | Nivåvalg, sammenstilling med dokumentfiler der XML-kobling er entydig. **Ikke** komplett dokumentobjektregister. |
| **Dokumentfil / Filformat** | **Operativt:** individuelt filregister, filformat-/PUID-filter, faglig vurdering, merknader og kopiering. |

Statusfilter for dokumentnivå: alle, faglig avvik, faglig akseptert, til avklaring, uten faglig vurdering, uidentifisert/flertydig, finnes i valgt formatliste. De øvrige nivåene er eksplisitte skall i a6 og må aldri fremstilles som komplett testdekning.

## Filidentifisering og vurderingsgrunnlag

### Faktiske filoppføringer

`noark5_workflow/operations/siegfried_stream_v022_a4.py` produserer allerede en fullført, Work-eid DWM/Siegfried-kjøring med følgende:

- `external_evidence/siegfried/<run>/manifest.json` med jobb-UID, kilde og SHA-256 for råresultater og inventar;
- `file_inventory.jsonl` med én relativ sti, størrelse og filens `mtime_ns` per dokument;
- `siegfried_files.jsonl` med ett faktisk Siegfried-resultat per fil, i nøyaktig samme rekkefølge.

A6 leser begge JSONL-filene i takt og publiserer en **komplett SQLite-projeksjon i Work** først etter at filantall og begge SHA-256-summer stemmer med manifestet. Kildestien må høre til valgte jobbs lagrede Source. Innhold fra andre jobber, mislykkede/partielle kjøringer eller en løs PRONOM-aggregatsum blir aldri brukt som konkret filreferanse.

Filidentifikasjon behandles separat fra formatvurdering:

- Én entydig PRONOM-treff gir PUID/formatnavn/versjon.
- Flere mulige PRONOM-treff står som **flertydig**, ikke automatisk godkjent.
- Ingen gyldige treff står som **uidentifisert**.
- Registrert Siegfried-feil står som **identifikasjonsfeil**.

### Arkivdelkobling

A6 kan lese `arkivstruktur.xml` fra den samme Work-jobbens registrerte Source. **Bare når XML-SHA-256 samsvarer med lagret Work-evidens**, kan filreferansen `dokumentobjekt/referanseDokumentfil` brukes til å knytte et konkret dokument til en native arkivdel-systemID. Kun entydige, komplette relative `DOKUMENT/...`-referanser kobles. Basename- eller tittelmatching brukes ikke. Dobbel referanse, ingen referanse eller utilgjengelig/ikke attestert XML gir **ukjent arkivdeltilhørighet**. Bare tilordnede dokumentfiler blir med i et valgt arkivdelfilter. Hele uttrekket viser alle individuelt registrerte filer.

### Regel- og faglig vurdering

Varig standard settes fortsatt i **Setup → Filformatvurdering**. Kontrollvisningen leser valgt grunnlag ved åpning og tillater midlertidig sammenligning uten å endre Setup:

- **Nasjonalarkivet, datert liste 2026-11-10:** eksisterende `app.format_policy_v0110_a4` og `config/formats/nasjonalarkivet_2026-11-10.json`. Treff betyr *på valgt liste*, ikke juridisk eller depotfaglig godkjenning.
- **Arkade 5 RAF-220301:** eksisterende historiske Arkade-vurderinger på PUID-aggregatnivå kan vises når de finnes i Work. De kommer **ikke** fra den aktuelle enkeltfilen og er ikke gjeldende norm i seg selv.

En bruker med registrert depotprofil kan legge inn en begrunnet faglig status per PUID: **faglig akseptert for dette uttrekket**, **avvik**, eller **krever avklaring**. Dessuten finnes merknad, spørsmål, oppfølging og akseptabelt avvik. Hendelsene blir historisert i det **eksisterende** rapportbundne `depot_annotations.json` (view_id `analysis`); ingen ny beslutningsdatabase, ingen endring av tekniske testresultater og ingen automatisk depotgodkjenning. Ved nytt Siegfried-rawgrunnlag arves ikke tidligere faglige vurderinger automatisk.

## PUID-utvalg, filtrert visning og filkopiering

Bruker velger PUID-er i en **avkryssbar liste**, eventuelt begrenset med arkivdel, status og fritekstsøk. Dokumentfilene vises sidevis med PUID, relativ dokumentsti, format, størrelse, eventuelt verifisert arkivdel og dokumentobjekt. Kopieringen omfatter kun avmerkede filtyper som samsvarer med valgt status-/arkivdelfilter. **Fritekstsøk avgrenser visningen, ikke kopieringen;** velg PUID-ene før kopiering.

Kopieringen krever en eksisterende målmappe som **ikke overlapper Source eller Work**. Resultatet legges i et nytt `DWM-filutvalg-<tid>-<id>`-område under valgt mappe, aldri direkte over eksisterende filer. Brukeren velger:

1. **Standard:** `fmt_14/`, `x-fmt_263/` osv. med dokumentfilene i PUID-undermapper.
2. **Flat:** alle filene under kopimappen, med sikker deterministisk navnedifferensiering ved kollisjoner.

Før hver fil kopieres, kontrolleres Source-sti, filtype, størrelse og modifikasjonstid mot det lagrede Siegfried-inventaret. Kopiert fil får SHA-256 og blir deretter lest tilbake for verifikasjon. Full oversikt over kilde, mål, størrelse, PUID, arkivdel-ID, dokumentobjekt-ID og SHA-256 skrives til `kopimanifest.jsonl`, samt `sammendrag.json`. **Ingen flytting, overskriving eller konvertering.** Ved kildeendring, avbrudd, feil eller kollisjon fjernes den ufullstendige mellomkatalogen uten å publisere en sluttmappe. Ved arkivdelfilter må også `arkivstruktur.xml` fremdeles stemme med det verifiserte grunnlaget.

**Avgrensning:** Kopifunksjonen identifiserer kopier av originaler, ikke en ny AIP eller selvstendig arkivoverføring. Målområdet må ha kapasitet og tilstrekkelige rettigheter. Sjekksum beviser kopiens byteidentitet på kopieringstidspunktet, ikke at formatet er bevaringsmessig egnet.

## Kode

- `app/noark5_document_workbench_v027_a6.py`: Work-evidens, SQLite-indeks, fil-/PUID-filter, klassifisering, merknader og sikker kopiering.
- `gui_qt/noark5_document_workbench_v027_a6.py`: nivåvelger, separat kontrollvindu, kilde-/statusvalg, checkbox-liste, paginering, merknader, bakgrunnstråder og kopidialog.
- `gui_qt/__main__.py`: legger til a6 etter a5 kun i ekte Qt-hovedvindu. Eldre Resultatvisninger, Veiledet KS og samlerapportmotorer er uendret.
- `tests/test_v027_a6_document_workbench.py`: kildeintegritet, nivåskall og endringstransaksjoner.

## Videre trinn

1. Fullstendige kildeobjekter for dokumentbeskrivelse/dokumentobjekt (også uten filreferanse), med Noark-metadata og A4-kommentarer per objekt.
2. Normative Noark 5-kontroller og faglige merknader per nivå, versjonsbundet til Noark 3.1/4.0/5.0 – ikke bare dagens DWM-avleveringsfunn.
3. Samlet, komplett kildebundet funnregister per arkivdel/objekt fra DWM, Arkade, XSD og XPath; ingen skjult avkorting.
4. Omfangs- og resultatbasert navigasjon fra samlerapporter og flere jobber, med jobb-UID som varig identitet.

## Praktisk test

Start fra repo-roten på `dev-0.2.7-alpha` **etter a5-fix2**:

```bat
py -m unittest discover -s tests -p "test_v027_a6_document_workbench.py" -v
py tools/release_gate.py --development
test.bat
```

Åpne Analyse for ett ferdig Noark 5-uttrekk, trykk **Noark 5-kontroller → Velg nivå / Filformater / Dokumentkopiering**, velg direkte **Dokumentfil / Filformat**, kryss av én eller flere reelle PUID-er, kontroller status og detaljer, og test først kopiering av et lite utvalg til et ufarlig og **tomt kontrollområde utenfor Source/Work**. Kontroller kopier og manifest. Test også arkivdel, avviksvurdering, flat struktur og dupliserte filnavn.

**Teststatus:** Full Windows/Qt-prøving og full `test.bat` gjenstår etter utpakking. Lokale målrettede tester verifiserer backend og kilde-/oppstartskontrakter, men er ikke en formell brukergodkjenning.


## A8 – PUID-utvalg, sortering og husket outputområde

- Venstre filtypeutvalg er en tabell med **Velg**, **PUID**, **Kat.**, **MIME** og
  **Filer**. Kolonneoverskriftene sorteres vekselvis stigende og synkende.
- Den sentrale **PUID-gruppetabellen** har tilsvarende sortering på alle
  kolonner, inkludert numerisk riktig sortering av antall filer og kopieringer.
  Sorteringen gjelder hele utvalget **før** sidevis visning; ingen PUID-grupper
  utelates når tabellen omfatter flere sider.
- Filnivået er fortsatt en eksplisitt neddrilling via en valgt PUID. Her beholdes
  kildeindeksens stabile, sidevise rekkefølge som egner seg for millionuttak.
- Et eget **Outputmappe**-felt viser valgt målmappe. Første kopiering ber om
  mappevalg, og deretter husker DWM samme målområde mellom øktene via
  `QSettings('IKAMR', 'DWM-Qt')`. Bruk **Velg outputmappe…** for å endre det.
  En bortfalt mappe velges på nytt.
- **PUID-undermapper** er standard kopieringsstruktur, men **Flat mappe**
  kan velges. Valget lagres i samme lokale innstillinger.
- En ny `DWM-filutvalg-...`-katalog opprettes for hver eksport, og kilde- og
  målhash samt kopihistorikk fortsetter å bruke eksisterende A6/A7-protokoll.
  Source og Work forblir adskilt fra målområdet.
- MIME er fortsatt en **veiledende kategori**, ikke verifisert MIME fra filinnhold
  eller en normativ Noark-godkjenning. Faglige vurderinger lagres separat.
- **Skalering:** Antall individuelle filer kan være over én million. PUID-rader
  er relativt få og kan sorteres som samlet datasett; det er ikke grunnlag for
  å sortere vilkårlig hele filregisteret i Qt-minne. Kopiering jobber strømmende
  fra kildeverifisert SQLite, aldri fra tabellradene.


## A9 – Formatvurdering per PUID og kompakt arbeidsflate

- Den sentrale **PUID-tabellen** viser nå **Formatvurdering** umiddelbart før
  **Faglig vurdering**. Formatvurderingen hentes direkte fra det aktive
  formatgrunnlaget (Nasjonalarkivets daterte liste eller historisk Arkade RAF).
  Kolonnen har kilde-/regeltekst i verktøytips og kan sorteres over alle
  PUID-gruppene **før** sidevis visning.
- **Faglig vurdering** er fortsatt et uavhengig, historisert Work-resultat.
  Verken PUID-identifisering eller treff i en formatliste er et formelt vedtak.
- Øverst over tabellen finnes **Merk alle · Fjern alle · MIN/MAX visning**.
  **MIN** skjuler venstre filtypevelger og høyre detaljpanel og lar den sentrale
  PUID-/filtabellen bruke skjermbredden. **MAX** gjenoppretter alle panelene.
  Avkryssing i hovedtabellen fungerer også i MIN, og detalj/vurdering kan
  åpnes fra verktøylinjen. Ingen valgt PUID, status, fil eller kommentar endres
  ved veksling. Visningsvalget lagres lokalt i DWM Qt-innstillingene.
- De eksisterende sikkerhetskontrollene, Work-kopihistorikken, målmappevalget
  og PUID-undermappene videreføres uendret.
- Eldre Analyse/Resultatvisninger og a5-objektnavigasjon påvirkes ikke.


## Supplerende formatklassifisering fra v0.3.0-a12

### Identifikasjon, lokal klassifisering og faglig vurdering

Siegfried/PRONOM er kilden til den opprinnelige identifikasjonen. Visningens
avledede kategori og MIME-gruppe er ikke en ny identifikasjon. I v0.3.0-a8
ble HTML-gruppene (bl.a. `fmt/96`, `fmt/98`, `fmt/471`) plassert i
Tekst / `text/html` fremfor Annet/ukjent. Dette krever ikke ny Siegfried-kjøring
når den lagrede evidensen er intakt. Faktisk uidentifiserte filer forblir
en separat gruppe.

Et konstruert eksempel er eksportert e-post i en HTML-fil, der et teksthode
med avsender, dato, mottaker og emne ligger i HTML-markering foran selve
HTML-dokumentet. At nettleseren kan vise filen, er nyttig ved manuell
undersøkelse, men beviser ikke en bestemt HTML-versjon eller formatvalidering.
Filendelsen alene er heller ikke tilstrekkelig identifikasjonsgrunnlag.

### Register og deling (a12)

DWM har et separat, applikasjonsnøytralt tilleggsregister. Det er ikke et
alternativt PRONOM-register eller en ny formatgodkjenningsliste.

| Identifikator | Eierskap og betydning |
|---|---|
| `fmt/NNN`, `x-fmt/NNN` | Offisielle PRONOM-identifikatorer; opprinnelig maskinevidens beholdes. |
| `tmp/001` osv. | Lokal definisjon, tildelt transaksjonelt av lokalt register. |
| `fil/001` osv. | Felles applikasjonsnøytral definisjon, utstedt av DAKM master. |

Lokal SQLite-katalog ligger under brukerens hjemmekatalog som
`.dakm/file_formats.sqlite`, ikke i jobben eller DWM-innstillingene.
Register-UUID, ID og heltallsversjon identifiserer en lokal definisjon.
Definisjonsversjoner er uforanderlige. Andre apper kan bruke samme katalog
etter avtalt kontrakt. DWM skal ikke bruke prefikset `dwm/`.

En definisjon har navn, kategori, MIME, valgfri relatert PUID, filendelser,
tekstmarkører og eventuell standardtekstreferanse. En regel krever at alle
bokstavtro (ikke regex) markører finnes uavhengig av store/små bokstaver i
første 64 KiB, eventuelt begrenset til filendelser. Tom markørliste betyr
kun manuell klassifisering. Filendelse alene gir aldri automatisk treff.
Et syntetisk forslag er «HTML – eksportert e-post» med `text/html`, relatert
`fmt/96`, `.html`/`.htm` og markører for e-posthode og HTML. Den relaterte
PUID-en er veiledende, ikke tildelt som maskinidentifikasjon.

A12 kan åpne registerdialogen fra filformatflaten, klassifisere markerte
opprinnelig uidentifiserte filer eller alle i omfanget, med begrunnelse,
og kjøre gjenbrukbare regler eksplisitt på ikke klassifiserte filer.
Flere regeltreff forblir uavklart; regelkjøring overskriver ikke tidligere
klassifisering. Manuell ny klassifisering historiseres.
Jobbens append-only register i Work
(`noark5_evidence/dwm_format_assignments_v030_a12.sqlite`) binder
klassifisering til jobb, opprinnelig kjøring/inventardigest og filens SHA-256,
med definisjonsversjon, metode, aktør, tidspunkt og begrunnelse.
Registerdialogen viser supplerende grupper og kan eksportere dem gjennom
den eksisterende kopiprotokollen. Hovedoversiktens opprinnelige PUID-tall
endres ikke. Ingen ny Siegfried-kjøring eller endring av Source kreves.

DAKM-konsumenten i a12 støtter valgfritt `file_formats` i den eksisterende
digest-kontrollerte JSON-kunnskapspakken, med `schema_version: 1` og
`definitions`. Feltet inngår i eksisterende `bundle_revision`.
Eldre pakker uten feltet fungerer som før. Fellesprofilen bruker `fil/`;
`standard_text_ref` skal vise til en reell standardtekstreferanse i katalogen.
Formatdefinisjon og faglig standardtekst er separate, koblede objekter.

A12 kan eksportere et lokalt definisjonsforslag som JSON (skjemaversjon,
type, opprinnelig register-UUID, tmp-ID, versjon og definisjon).
Ingen filnavn, filevidens, kildeinnhold eller individuelle merknader skal
følge med; kontrollér også at regelmarkørene ikke røper sensitive data.
Masterimport, faglig kvalitetssikring, tildeling av `fil/NNN`, publisering
og varig mapping fra opprinnelig tmp-identitet til fil-identitet er **videre
DAKM-arbeid**, ikke etablert masterfunksjonalitet i a12. Samme tmp-nummer fra
forskjellige registre er ikke samme definisjon. Historiske klassifiseringer
skal ikke omskrives ved publisering.

### Neste krav: manuell identifikasjon med eksisterende PRONOM-PUID

**Avklart krav, ikke implementert i a12:** Arkivaren skal også kunne velge
en eksisterende `fmt/NNN` eller `x-fmt/NNN` direkte for opprinnelig UNKNOWN,
etter selvstendig kontroll. Dette skal ikke kreve en tmp-definisjon.
Søk/velg fra et versjonert PRONOM-kataloggrunnlag; avvis ukjent ID.
Ikke tildel vilkårlig nærmeste PUID automatisk.

- Velg enkeltfiler, markert utvalg eller alle i uttrykkelig bekreftet omfang.
- Registrer separat manuell identifikasjon, valgt PUID og katalogversjon,
  aktør, tidspunkt, metode, begrunnelse og henvisning til eventuell
  ekstern test; bind til original kjøring, filidentitet og SHA-256.
  Behold opprinnelig UNKNOWN og råevidens uendret. Ny faglig identifikasjon
  skal kunne erstatte den aktive tilleggsklassifiseringen uten å slette historikk.
- Vis original PUID og supplerende identifikasjon side om side, med tydelig
  kilde/metode. Tilby original og supplert opptelling/filter uten dobbelttelling.
  En fil teller én gang i valgt supplert gruppering; uavklarte rester vises.
- Støtt kopiering etter supplerende gruppe og registrer både original PUID
  og manuell ID/proveniens i manifest og historikk. Formatvurdering kan
  bruke valgt regelprofil for den manuelle PUID-en, men resultatet er
  fortsatt ikke faglig godkjenning eller automatisk PRONOM-evidens.
- Ikke endre Source, opprinnelige rapporter eller rådata, og ikke kjør
  Siegfried på nytt bare for å registrere manuell identifikasjon.

Akseptanse: syntetiske UNKNOWN-filer, valg av reell `fmt/` og `x-fmt/`,
ugyldig ID, delutvalg og alle, endret begrunnelse/klassifisering, gjenåpning,
endret kildehash, avstemming av begge visningsmodi, kopimanifest og uendret
originalevidens. Prøv også konflikt mellom lokal regel og tidligere manuell
identifikasjon. Integrasjon av de supplerende gruppene i ordinær Analyse,
filtre, rapportering og faglig vurdering skal testes separat.


### DWM-implementasjon fra a13

Manuell tilordning av offisiell PUID benytter ID-er i verifisert eksisterende
Siegfried-register og eventuelt den valgte digest-kontrollerte DAKM-katalogen.
Uten DAKM er valget begrenset til observerte, entydige PUID-er. Ukjent ID
avvises. Metode `manual_pronom` og katalogrevisjon registreres separat; ingen
regel kan automatisk tilordne offisiell PUID. En relatert PUID i en tmp-/fil-
definisjon er fortsatt bare en referanse, ikke en manuell identifikasjon.

Supplert formatoversikt i PUID-vinduet viser original telling, innkommende
tilordninger, omklassifisering ut av originalgruppen og effektiv telling.
Summen er uendret. En manuell tilordning til allerede observert PUID øker
den effektive gruppen, uten å endre originaltallet. Supplerende filutvalg
åpnes i klassifiseringsdialogen; kopimanifest beholder begge identiteter.
Ordinær filkopiering og formatregler gjelder originalvisningen. Øvrige
Analyse-/rapportflater og samlet effektiv kopihistorikk er videre arbeid.

Master kan publisere valgfrie `file_formats.approvals` i samme pakke:
hver rad har `origin` med `registry_uid`, `id` (tmp) og `version`, samt
`target` med `id` (fil) og `version`. Målversjonen må finnes i
`definitions`; duplikater avvises. DWM bruker mappingen etter eksplisitt
operatørvalg i valgt arkivomfang, kontrollerer kildehash og historiserer
`master_approved` med opphav og pakkerevisjon. Tidligere rader beholdes;
gjentatt bruk er idempotent. Lokale regler på nøyaktig godkjent versjon
undertrykkes ved ny regelkjøring, mens øvrige lokale versjoner består.
Masterens mottak, review, godkjenning og publisering er separat DAKM-arbeid.
