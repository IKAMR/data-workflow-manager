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


### Samlingsmerknader i Analyse

Velg en metadatakontroll i Analyse og trykk **Samlingsmerknad…**, eller velg
PUID i Noark 5-kontroller/PUID-oversikt og bruk **Samlingsmerknad…** eller
**Faglig vurdering…**. Dialogen viser antall, valgt uttrekk/arkivdel og
medlemsliste med sidevis søk. Velg alle lagrede avviksforekomster, én
verdigruppe (kun faktisk lagrede avvik), alle filer i PUID-gruppen, eller
avmerk konkrete forekomster/filer. Søk alene avgrenser ikke samlingen.
Individuelt håndplukket utvalg er begrenset til 5 000 medlemmer; hele
kontrollen/PUID-gruppen lagres som selektor uten en slik utvalgsgrense.
Fritekst fungerer også uten DAKM. Standardtekst kan settes inn og tilpasses;
valgt kilderevisjon og språk bevares. Det tidligere A28-valget **Gjenbruk
standardtekst på flere referanser…** er fortsatt en egen operasjon som lagrer
separate merknader på hver referanse.

Én post i `depot_annotations.json` får et additivt `collection`-felt med
`schema=dwm.analysis.collection.v1`, `collection_id`, domene, kontroll/PUID,
omfang, utvalgsselektor, antall, kildeidentitet/hash, vurderingstype og
DAKM-proveniens. Metadata har stabile funn-ID-er og avvikspopulasjonens hash;
filutvalg har dokumentindeksens og Siegfried-inventarets identitet og konkrete
filstier/indeks-ID-er for håndplukkede filer. Hele grupper kan rekonstrueres
fra det bundne evidensgrunnlaget. En metadata-samling gjelder lagrede avvik,
ikke alle produksjonsverdier eller alle objekter i uttrekket. Per arkivdel
viser filsamlingen bare entydig XML-koblede filer. Et valgt år begrenser ikke
udaterte metadatakontroller. Ufullstendig, endret eller tvetydig evidens sperrer
ny lagring. Rapportbinding, bruker, tid og eldre poster beholdes; Source
endres ikke. Merknad er ikke vedtak. Bare en eksplisitt aksept/avviks-/
avklaringsvurdering for hele PUID-gruppen i hele uttrekket endrer dens
faglige status; delutvalg får egen vurdering. Formatstatus og teknisk
identifikasjon endres ikke av standardtekst. Registeret skrives atomisk,
men samtidige skrivere i samme Work støttes fortsatt ikke.

`app.collection_annotations_v027_a31.collection_export_rows` gir det
strukturerte, historiske samlingsgrunnlaget for videre rapportintegrasjon.
Det genererer ikke en KS- eller depotrapport og gir ikke automatisk
rapportinkludering eller formell godkjenning. Ny indeks/kildegrunnlag må
verifiseres før historiske delutvalg kan brukes i en ny vurdering.

### Faglige registreringer i KS- og depotrapport

I **Kvalitetssikring og godkjenningsrapport – UTKAST**, fanen
**Rapportutkast**, velg **Velg faglig rapportinnhold…**. Bruk separate
mottakeravkrysninger for Analyse-merknader, PUID-vurderinger, samlingsmerknader,
depotvurdering, kildebundet perioderegister og kontrollkontekst. Ingen av
disse nye mottakervalga er forhåndsvalgt. Eksisterende Veiledet KS- og
sjekklistevalg beholdes; endre dem i sine respektive arbeidsflater.
Forhåndsvis KS/depot separat. Målform gjelder overskriftene i det nye faglige
tillegget; tidligere lagret tekst og DAKM-revisjon gjengis uten oversettelse
eller ny kunnskapsbaseforespørsel.

Komplett eksport beholder alle tekniske funn og de etablerte rapportfilene,
og legger til mottakerspesifikke `ks-faglige-vurderinger` og
`depot-faglige-vurderinger` i HTML, CSV og JSONL. Én registrering per merknad
og mottaker; samlingsantall er ikke nye funn og summeres ikke på tvers av
overlappende samlinger. Historiske PUID-merknader uten samlingsgrunnlag har
ukjent medlemstall. Nyere samlinger kontrolleres mot deres eksakte lagrede
Work-grunnlag, uten ny Source-skanning. Merknader med endret eller manglende
samlingsgrunnlag er sperret for inkludering. Eldre periodevurderinger krever
samsvarende rapport-run-ID og kandidatgrunnlag. Mottakervalg gjelder den
aktuelle rapportøkten; endrede faglige registre krever nytt valg.

Rapportpakken er et utkast. Hele pakken inneholder begge mottakernes filer
og må ikke deles samlet med arkivskaper. Nye registerfiler og endrede
rapportoversikter inngår i evidensmanifestets SHA-256-liste. Originale
rapporter, merknadsregistre, tekniske testutfall og Source forblir uendret.

## Samlet faglig status per uttrekk og arkivdel

I **Analyse → Samlet faglig status…** eller **Kvalitetssikring og godkjenningsrapport – UTKAST → Rapportutkast → Samlet faglig status…** vises ett kildeverifisert øyeblikksbilde av valgt Work-jobb. Analyse bruker den eksakte valgte originalrapporten; den eksisterende A12-indeksen kan bygges eller gjenbrukes, uten å kjøre Noark-/Siegfried-/Arkade-kontroller på nytt. I KS brukes det allerede innlastede A12-grunnlaget.

- **KS-funn**: alle unike kildebundne funn i komplett A12-register, med uendret nivå og kilde. Dette er ikke antall planlagte eller kjørte tester. Uttrekksraden inkluderer alle funn, også eksterne og manuelle observasjoner.
- **Direkte KS-vurdert**: én gjeldende, kildebundet KS-vurdering per funn. Vurdert betyr ikke automatisk lukket eller akseptert. «Til avklaring (KS)» teller gjeldende direkte KS-status; andre faglige registreringer vises separat.
- **Samlingskoblet**: unike metadataavvik fra verifiserte a31-samlinger, koblet via samme `delivery-funn.jsonl`-SHA, metadata-ID, forekomst-ID og arkivdel-ID til A12. Overlappende samlinger og direkte vurderinger dobbelttelles ikke i «Uten påvist kobling». Samlinger uten dokumentert KS-binding vises i faglig register, men regnes ikke som påvist funndekning.
- **Faglige poster**: distinkte lagrede registreringer fra a32-katalogen og alle gjeldende sjekklisteposter, også interne svar. Arkivdelrader viser egne registreringer; samlingskoblinger på tvers av omfang vises separat. Hele uttrekket summerer registreringene én gang hver. Dokumentfil-/PUID-grupper og eldre merknader er ikke KS-funn, og det utledes ikke samlet fildekningsgrad eller faglig PUID-status fra historiske merknader.
- **Sjekkliste**: direkte, manuelt besvarte kontrollpunkter i valgt omfang mot eksisterende katalog. Uttrekkets egen nevner er ikke summen av katalogen for alle arkivdeler. Fritekstpunkter og svarhistorikk vises separat; mottakervalg beholdes.
- **Depot- og periodevurdering**: gjeldende lagret vurdering for eksakt omfang. Uttrekkets vurdering arves ikke av arkivdeler. `depot_assessment_parts.json` leses med rapport-SHA, eksisterende jobb-ID-binding og native system-ID; disse vurderingene er også valgbare i det eksisterende faglige rapportutvalget. Ingen beslutning opprettes i statusoversikten.

Manglende eller dupliserte system-ID-er gir ukjente arkivdeltall. Funn uten sikker arkivdel samles i egen rad og beholdes i uttrekkstotalen. Ingen fordeling etter navn, radnummer eller antatt XML-kontekst. Faglige poster med sperret grunnlag kan inspiseres, men teller ikke som verifisert faglig dekning. Uleselig eller motstridende hovedgrunnlag gir uttrykkelig utilgjengelig status, aldri null som erstatning. Oppdatering kontrollerer alle leste kildehasher og KS-/sjekklisterevisjoner på nytt; gamle tall fjernes ved feil.

Oversikten er intern og skrivebeskyttet. Den endrer verken Source, kontrollresultater, merknadsregistre eller mottakervalg. Innlasting skjer i egen Qt-arbeider; store eksisterende evidensfiler kan kreve tid til hashkontroll. Lukk og oppdater den opprinnelige Analyse/KS-visningen hvis rapport eller indeks er erstattet. Statusoversikten sendes ikke automatisk til arkivskaper.


## Flerjobb-analyse og sammenligning

Åpne **Rapport → Flerjobb-analyse…** eller **Analyse → Flerjobb-analyse…**.
Velg 2–50 jobber i gjeldende jobbliste, eventuelt én eksakt originalrapport
per jobb, og trykk **Sammenlign / oppdater**. Automatisk rapportvalg følger
A12/A24 (entydig original eller eksplisitt valgt A250), ikke nyeste mappenavn.
Sammenligning krever samsvar mellom jobblistens job_uid, Work/job.json og
originalrapportens jobbmanifest. Like arkivdelnavn/system-ID-er i ulike
uttrekk slås aldri sammen. Duplisert jobbidentitet eller Work blokkeres.

Fanene viser lagrede strukturtall, arkivdeler, A33-faglig status, separate
periode-/datoserier, metadatakontroller per Noark-versjon og dokumentfilantall
per PUID. Metadataavvik med samme ID i forskjellige versjoner er separate
rader. Ingen sum eller vurderingsprosent på tvers av jobber. – betyr ukjent
eller ikke sammenlignbart; 0 i PUID-matrisen betyr at den aktuelle gruppen
ikke finnes i et komplett verifisert dokumentinventar. Søk, sorter og kopier
den viste siden til utklippstavlen. Endring i utvalg fjerner gamle tall.

Faglig status gjenbruker A33; A12-indeksen kan bygges fra lagret Work. Den
utleder ikke vedtak eller kopierer private merknadstekster til sammenligningen.
Filformater leses sekvensielt fra siste fullførte Siegfried-manifest og
råfil/inventar i Work, med A6-klassifisering, A29-dokumentomfang og
SHA-256-/antallsavstemming. En privat midlertidig SQLite-tabell sikrer unike
filstier uten et stort permanent register. Ingen dokumentbytes leses, og
Source kan være frakoblet. Lagret Source-sti må kunne sammenholdes direkte
med Work-jobbens kildefelt; flyttede eller tvetydige stier gir ukjent status.
Nyere historiske kjøringer uten sikkert DOKUMENT/DOKUMENTER-omfang erstattes
ikke stilletiende av eldre kjøringer. PUID-sammenligning viser siste
fullførte dokumentinventar, som kan ha annen kjøretid enn valgt depotrapport;
versjon/signatur, run-ID og hasher vises i Kilder og begrensninger.

Store rapporter (over 64 MiB), svært store kontrollfiler og ufullstendig eller
motstridende evidens kan ikke leses i denne visningen. Innlasting skjer jobb
for jobb i en Qt-arbeider; velg bort KS eller filformater for en raskere
strukturvisning. Hver jobb er et separat tidspunkt, ikke en transaksjon på
tvers av Work-områder. Delvis tilgjengelige jobber beholder uavhengig,
verifiserbart grunnlag. Ingen nye Noark-/Arkade-/Siegfried-kontroller,
merknader, depotbeslutninger eller formelle samlerapporter opprettes.

### Publisert Siegfried-evidens og kjøretid

A210 velger kun publiserte Siegfried-manifester i Work. `.partial-*` og andre skjulte arbeidsmapper kan være bevart etter sikker kopipublisering; de er ikke egne ferdige kjøringer, og telles ikke som evidenskandidater. De slettes ikke. Ulike identiteter i en ordinær publisert mappe forblir en sperre. A35s krav ved eksplisitt etterkontroll er uendret.

Nedtrekkslisten i kjøreloggen og oversikten over faktiske lagrede kjøringer bruker lokal tid fra operativsystemet, inkludert gjeldende historisk sommertid. Logginnhold, kjørings-ID og UTC i Work beholdes uendret; eldre tidsstempler uten offset merkes med ukjent tidssone.
