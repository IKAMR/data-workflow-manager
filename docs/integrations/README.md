# Integrasjoner

- [Arkade 5](arkade5/) – kontroll, evidens og resultatimport
- [DIAS og SIARD](dias/) – metadata, pakking og proveniens
- [Digital Archive Knowledge Manager](#digital-archive-knowledge-manager-dakm) – felles faglige standardtekster
- [Eldre integrasjonsnotater](../history/alpha/) – blant annet Siegfried/PRONOM fra tidligere utviklingstrinn

## Digital Archive Knowledge Manager (DAKM)

DWM leser en lokal, skrivebeskyttet JSON-kunnskapspakke fra
[DAKM](https://github.com/IKAMR/digital-archive-knowledge-base).
DAKM er redigerings- og godkjenningsverktøyet; DWM endrer ikke kunnskapsbasen.

Fra DAKM-repoet (PowerShell):

```powershell
py -m app build-bundle local\knowledge-common.json --strict
```

Velg filen i **Setup → Kunnskapsbase**, velg Bokmål eller Nynorsk,
trykk **Kontroller / last inn på nytt** og **Lagre**. Tom filsti deaktiverer
oppslagene. Pakken må ha felles profil `profile.common`; depotprofiler er
ikke aktivert i DWM. Referansekatalog uten godkjente tekster er gyldig.

I **Analyse** velger man et metadata-delresultat (M-nummer med kjent
Noark-versjon) eller PUID og åpner **Standardtekster**. I **Noark 5-kontroller →
PUID-oversikt** er samme oppslag tilgjengelig i MIN og MAX. I kommentardialogen
og filformatets faglige vurdering kan man eksplisitt sette inn og redigere
valgt standardtekst. Ved lagring brukes eksisterende Work-kommentarer;
DAKM-referanse, vurderings-/oversettelsesrevisjon, språk, Noark-versjon og
pakkerevisjon legges til merknadsteksten. Dette er tekstlig proveniens, ikke
et separat strukturert vedtaksregister. Ingen automatisk godkjenning eller
endring av identifisert PUID, formatregler, Noark-kontroller eller Source.

Bygg en ny pakke etter godkjente endringer i DAKM. **Last inn på nytt** i
oppslaget kontrollerer den oppdaterte filen uten ny uttrekkskjøring. Manglende
pakke, ugyldig kontrollsum, ukjent referanse eller manglende tekst på valgt
målform vises eksplisitt; ingen automatisk språkerstatning eller bruk av utkast.
SHA-256-kontrollen dokumenterer integritet, ikke signert utgiverautentisitet.

### Analyse, standardtekststatus og felles merknader

I Analyse og PUID-oversikten viser kolonnen **Standardtekst** antall brukbare,
godkjente tekster på valgt målform. Uten godkjent tekst betyr et kjent,
versjonsrelevant katalogtreff uten brukbar tekst; det er ikke det samme som
ukjent referanse, uavklart versjon eller manglende/ugyldig pakke. Bruk eget
standardtekstfilter sammen med eksisterende kontrollstatus, søk og omfang.
Analyse har i tillegg med/uten merknad (inkludert arvede og underordnede
merknader); dette er ikke faglige vedtak. PUID-oversikten har med/uten faglig
vurdering, uavhengig av standardtekst og formatregler. Kopiering fra filtrert
PUID-utvalg følger som før de valgte og filtrerte gruppene.

**Felles merknad** åpnes fra et delresultat med godkjent tekst. Velg én
vurdering og merk eksplisitt mål (maks 50 per lagring). Bare faktiske,
filtrerte delresultater av samme type eller PUID-grupper i valgt uttrekk kan
velges. Samme vurderings-ID, vurderings-/språkrevisjon, målform, pakkerevisjon
og tekst må være godkjent for hvert mål. Relaterte referanser eller identisk
ordlyd er ikke tilstrekkelig. DWM kontrollerer pakken på nytt før lagring.
Tilpass teksten, bekreft og lagre separate merknader med proveniens per mål.
PUID-merknader gjelder hele uttrekket, også når kandidatlisten er avgrenset
til en arkivdel. Analyse-merknader bruker det dokumenterte delresultatomfanget.
Ingen status settes automatisk. En referansespesifikk standardtekst kan ikke
lagres som en arvet merknad på hele hovedområdet.

Lagringen bruker de eksisterende Work-registrene, ikke en ny vurderingsdatabase.
Ved feil stoppes videre lagring, med liste over fullførte og ikke forsøkte mål.
Dette er ikke en transaksjon på tvers av merknader; kontroller Work før ny
lagring. PUID-lagring bevarer eksisterende indeksintegritetskontroll per mål.

**Kunnskapskatalog** gir separate, skrivebeskyttede oppslag i alle datasett,
inkludert tester, kontrollpunkter, verdisett og verdier. Bruk eksakt
katalog-ID eller navn og velg dokumentert Noark-versjon ved behov. Katalogen
er ikke en automatisk kobling til hver enkelt DWM-/Arkade-/KDRS-test eller et
bevis på normativ dekning. **Oppdater DAKM** leser en ny pakke uten omkjøring;
allerede lagrede merknader beholder sin opprinnelige tekst og proveniens.

For DWM-integrasjonen er `app/dakm_consumer/` identisk med DAKM a5-kildecommit
`bee02952432d45c209c1c1c4563350d918b5a733` (`dakm_consumer/__init__.py` og
`dakm_consumer/contract.py`). Standardbibliotek; ingen Excel-/ODS-avhengighet
i DWM. Pakkeformat: `bundle_schema_version=1`. Se
[Consumer API](https://github.com/IKAMR/digital-archive-knowledge-base/blob/bee02952432d45c209c1c1c4563350d918b5a733/docs/CONSUMER-API.md).
Ingen rapportgenerator, automatisk resultatkobling til alle test-ID-er eller
fullstendig Noark-kravdekning innføres med denne integrasjonen. Avklar kildekodens og fagtekstenes
lisensvilkår før offentlig distribusjon.

## Siegfried og dokumentavstemming (Noark 5)

DWM skanner én entydig toppnivåmappe med navn `DOKUMENT` eller
`DOKUMENTER` (uavhengig av store/små bokstaver), inkludert undermapper.
XML, XSD, leverandørdokumentasjon og andre parallelle mapper omfattes ikke.
Manglende, flertydig eller lenket dokumentmappe avvises; hele uttrekket brukes
aldri som fallback. Mapper som er symlenker/junctions, følges ikke.

Analyse viser lagret inventarsum og differanse mot rapportert objektantall.
PUID-oversikten bygger eller gjenbruker en separat Work-indeks med dokumentomfang,
manifest-/inventarhash og råfilhash. XML-avstemming krever verifisert kildehash
for arkivstruktur.xml. Fysiske filer, dokumentobjekter, dokumentbeskrivelser,
unike brukbare referanser og referanseforekomster er forskjellige mengder.
Gjentatte referanser, objekter uten brukbar referanse, manglende referanser i
inventaret og filer uten gjenfunnet brukbar referanse vises separat. Uten
kildeverifisert XML er detaljene ikke dokumentert; de settes ikke til null.
Divergens er ikke automatisk et avvik eller en faglig godkjenning.

Tidligere Siegfried-kjøringer og indekser beholdes. Historiske resultater med
omfang hele uttrekket eller ukjent omfang brukes ikke som dokumentinventar i
den nye Analyse/PUID-visningen. Kjør Siegfried på nytt for berørte jobber og
oppdater avhengige resultater/rapporter. Korrekt dokumentavgrenset råevidens kan
gjenbrukes uten ny filidentifikasjon; første åpning bygger ny avstemmingsindeks.
Tidligere merknader er bundet til sin rapport/råkjøring og flyttes ikke automatisk.
Øvrige eldre rapportvisninger er ikke endret til den nye avstemmingsmodellen.

Nøytral PUID-merknad har egen visningsstatus; den erstatter ikke en tidligere
faglig beslutning. Merknadsstatus og teknisk identifikasjon er separate.

[← Teknisk dokumentasjon](../README.md)
