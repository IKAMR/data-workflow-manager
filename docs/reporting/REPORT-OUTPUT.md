# Rapport-output

## a31 – uttrekkets faglige ingress og hovedtekst

Hovedvurderingen registreres under trinn 7, Hele uttrekket, Registrer
depotvurdering. Lagret felt reason er fortsatt hovedtekst; valgfri ingress
lagres som eget felt i samme revisjon av depot_assessment.json. Eldre
poster uten ingress leses uten konvertering. Åpne gjeldende tekst og
lagre eksplisitt ny vurdering. Formell beslutning og vilkår er separate.

Rapportparametere har egne per-rapport valg: vis ingress øverst (ja/nei)
og hovedtekst under ingress / i eget senere kapittel / ikke ta med.
Standard begge med øverst. Profilens generelle innledning er ikke
uttrekkets ingress. Hele posten må være faglig valgt i eksisterende
rapportvalg. Ved utelatelse blankes den valgte tekstverdien i
publiseringskopien før alle faglige registerfiler og formater genereres,
ikke bare i PDF/HTML. Valgt status og formell dokumentasjon beholdes.
Ingen endring av kilde, historikk eller kontrollstatus.

Valget `report_assessment_text` og SHA-256 fryses i manifest, samt
katalogrevisjon og faktiske filhash som før. Første side i PDF/Word
syntetisk verifisert med kort ingress. Lange tekster kan naturlig
fortsette på neste side. HTML er grunnlaget for ODT; Writer-akseptanse
gjenstår. Motstrid er et eksplisitt varsel, ikke en ny faglig beslutning.

## a29 – brevforside og sluttkontroll

Faglig brevutkast er fortsatt en presentasjonsmal, ikke et godkjenningsbrev
eller nytt vedtak. Forsiden viser identitet, valgfrie referanser (avtale,
pakke, journal og faktisk mottaksdato), lagret teknisk status og valgt
faglig vurdering før omfang og valgte A–D. Alle tekniske kildeposter
følger komplett register uavhengig av omfang; E styres som før per
dokumentformat. Brevfelt fra valgt Work er forslag, ikke verifisert
journalinformasjon. Uoppgitte referanser er ikke oppdiktet.

`report_letter_context` og `report_letter_context_sha256` fryses i
manifestet for brevmal; eldre rapporter forblir lesbare. Ingen brevfelt
lagres i portabel rapportprofil eller endrer Source, Work, tellinger eller
depotvedtak. Standard- og sammendragsmal forblir tilgjengelige.


## a28 – leveranserelasjoner og dokumentversjoner

I rapportprosessen kan utførende registrere jobbkontekst med eksplisitte
kildereferanser: kildebase (produksjon/HIST/annen/ukjent), migrering og
uttrekksmetode (metode, aktør, dato, kilde), relaterte uttrekk (type,
entydig leveranse-ID/ev. Work-UID, relasjonsretning og kilde) og
dokumentversjoner (produksjons-/arkiv-/annen rolle, beskrivelse og kilde).
Referansene er oppgitt av utførende; ingen automatisk kildeverifikasjon,
kobling ut fra filnavn, filklassifisering eller ny teknisk analyse.
Fysiske/logiske tall og vurderinger gjelder kun det valgte uttrekket.

Lagres uttrykkelig i valgt Work, ikke i portabel system- eller rapportprofil.
Ny depotgrunnlagsrevisjon krever ny gjennomgang og lagring. Valg i
rapportdialogen avgjør om konteksten medtas. R08 migrering, R09 relaterte
uttrekk, R15 dokumentversjoner (i R10-gruppen) følger eksisterende
kapittelrekkefølge, uavhengig av standardomfang. Ingen kontekst/utelatt
gir ingen nye kapitler. Ukjente opplysninger i valgt kontekst markeres.
Samme HTML/PDF/DOCX/ODT-produksjonskjede; ingen nye vedtak eller vedlegg.

Manifestet fryser `report_delivery_relations` (schema, binding, author,
registered_at, data) og `report_delivery_relations_sha256`. Backend
avviser feil Work/revisjon eller usamsvar med lagret kontekst, samt
endring etter forhåndsvisning. Nye a26-felt: source_base, migration_method,
migration_actor, migration_date, related_production_id, related_hist_id,
related_siard_id, document_version_roles. ID-felt gir kun verdi ved
entydig registrert ID; manglende/flere ID-er gir ukjent. Roller er
registrerte, ikke observerte filversjoner. Valgt kontekst inngår med
avtrykk i tekstforslagsbindingen; eksisterende eksplisitte beslutninger
og minimal utelatelse beholdes. Standardtekst er fortsatt ikke vedtak.

## a27 – profilbundet kapittelrekkefølge og faste brevmaler

Enkel/Medium/Full bruker fortsatt eksisterende profilvarianter og
standardrekkefølge uten tilpasning. Valgfritt `layout` i samme variant:
`order` (tom = eksisterende rekkefølge, ellers eksakt permutasjon av
ni kapittelgrupper), `texts` (ordnet liste med resource_id, revision,
sha256), `template` (standard, summary, letter). Bind eksakt ressurs
fra eksisterende tekstregister, aldri siste revisjon. Ved manglende
lokal ressurs, importer eksakt fil eller fjern/endre binding
eksplisitt; rapportgenerering sperres inntil avklart. Profilutveksling
inneholder referanser, tekstfiler eksporteres separat.

Samme depotprofilbygger og per-rapport overstyring. Egen rapportprofil
kan lagre hele effektive varianten (valgfritt variantfelt), inkludert
eksisterende kapitler, detaljer, ingress, format og vedlegg,
ikke bare eldre a11-felter. Per-jobb valg påvirker ikke lagret profil
før eksplisitt lagring. A26-bekreftelse gjelder også profilvalgte
dynamiske ressurser.

| Gruppe | Faktisk eksisterende innhold / tilhørende tekster |
| --- | --- |
| R04 | Faglige restpunkter og tekster R01–04 |
| R05 | System og lokal historikk R05–06 |
| R08 | Migrering/uttrekksmetode (a28: registrert kontekst og valgte tekster) |
| R09 | Relaterte uttrekk (a28: registrerte relasjoner og valgte tekster) |
| R10 | Samlet innhold, arkivdeler, periode, årsvolum, inventar/formater og sjekkliste R07/R10–16/R20 |
| R18 | Funnstatus, avvik, samlevurdering, komplett register |
| R19 | Faglige merknader |
| R17 | Teknisk kontrollstatus |
| R21 | Kildebelegg/integritet og vedleggstekster R21–22 |

Identitet, utkaststatus, valgt samlet vurdering og obligatoriske
registre står fast. R-ID-ene for deler som deler faktisk grunnlag
er gruppert; flytt komplette eksisterende kapitler, ikke splitt
tabeller eller fjern kildedata. Ukjente kapitler beholdes.
Valgte tekster følger tilhørende R-gruppe ved tilpasset rekkefølge
(ellers eksisterende felles tekstseksjon). Avkryssing av hoved-/detaljmoduler
og vedlegg A–E fungerer som før. Nummerering, innholdsfortegnelse og
dokumentrenderer arbeider på endelig rekkefølge.

Presentasjonsmalene: standard (som før), kort faglig sammendrag
(a25), faglig brevutkast (rent brevhode/emne, samme faktiske identitet,
status og valgt samlet vurdering, deretter samme detaljrapport og
vedlegg). Dette er faste strukturer, ikke .docx/.dotx-malimport,
selvstendig signert godkjenningsbrev eller nytt vedtak; adressat/
journalføringsfelt og visuell tilpassing til faktiske manuelle brev
avklares ved senere akseptanse. Ingen mottaker som innholdsfilter.

Manifest: `report_layout` med eksakt effektivt oppsett,
`report_layout_sha256`, `report_front_page` og eksisterende frosne
tekstrevisjoner/forslag. Avvis uoverensstemmelse mellom valgte
referanser, profil, manifest og mal. Eldre pakker uten layout
beholdes. Utelatte forslag inneholder fortsatt ikke teksten/verdiene.

## a26 – feltutfylling, regler og faglig bekreftelse

Én motor og eksisterende rapportdialog. Ressurser kan bruke
`{{archive_creator}}`, `{{archive_owner}}`, `{{depot}}`, `{{reviewer}}`,
`{{job_id}}`, `{{job_name}}`, `{{system_name}}`, `{{system_vendor}}`,
`{{system_version}}`, `{{report_date}}`, `{{report_id}}` og
`{{technical_status}}`. Effektive rapportparametre kan være arvet fra
leveransemetadata, bruker-/systemprofil eller kontrollert/redigert av
bruker: ikke påstå at de er selvstendig verifisert. Jobb-ID/-navn og
teknisk status leses fra bundet Work-snapshot. Dato er lokal ISO-dato
fra rapportens frosne tidsstempel med tidssone; ID er samme rapport-ID
som i rapportmanifestet. Ingen uttrekksinnhold leses på nytt for utfylling.

Valgfri regel per revisjon: `rule = {field, operator, value}`.
Operatorer: present, missing, equals, not_equals (ett felt).
Lik/ulik er eksakt, skiller store/små bokstaver etter trimming; ved
manglende felt er lik/ulik uavklart, aldri automatisk treff. Oppgitt/
mangler bruker eksplisitt fravær av verdi. Ingen vilkårlig evaluering,
regex, uttrykk eller rekursiv substitusjon. Tekst maks 5000 tegn i
ressurs, maks 10 000 tegn i utfylt/redigert forslag; felt maks 500 tegn.

Før rapporten genereres, vis hvert dynamisk eller regelstyrt forslag,
kildeverdier, regelutfall og rapport-ID. Brukeren redigerer og bekrefter
treff med alle tekstfelt til stede, eller utelater. Uavklart/ikke treff
kan bare utelates eller føre til avbrutt generering. En manuell rettelse
av rapportparametre krever ny generering/bekreftelse. Statisk tekst uten
regel beholdes uendret fra a25. Ingen ny faglig registrering eller
godkjenning; rapporten er fortsatt UTKAST og teknisk status separat.

Backend reavleder forslag fra frosne parametre, Work, katalogrevisjon og
rapportidentitet før staging. Ugyldig eller endret bekreftelsesavtrykk
avvises. `report_text_resources` beholdes for statiske revisjoner;
`report_text_resolution` fryser dynamiske inkluderte forslag med
ressurs-/forslags-/bekreftelsesavtrykk, feltverdier og kilde, regelutfall,
opprinnelig forslag og faktisk bekreftet tekst. Både opprinnelig og
redigert tekst/verdier er i manifestet, som ikke er anonymisert.
Utelatte forslag fryser kun ressurs-ID/revisjon, avtrykk, binding og
regelutfall/manglende feltnavn – ikke innhold eller feltverdier.
Verifiser frosne forslag og beslutningsavtrykk ved pakkeverifikasjon;
historiske statiske manifester fortsetter å virke. HTML, PDF og DOCX
bruker samme bekreftede tekst; ODT bygger på DOCX.

A26 utvider ikke selve R-modulbyggeren eller standardomfangene.
Profilbinding, rekkefølge og egne brev-/sammendragsmaler følger a27.

## a25 – enkel standardrapport, tekstressurser og ren sammendragsforside

Enkel/Medium/Full skal fortsatt være direkte rapportvalg. LEGO er
**valgfri tilpasning**: den eksisterende byggeflaten skjuler
rapportdeler, detaljmoduler og A–D til brukeren velger å vise dem.
Skjuling endrer ikke aktuelle verdier. Profilens effektive valg og
formater er fortsatt styrende; ingen parallell rapportmotor.
PDF/DOCX/ODT kan velges uavhengig, HTML og komplett kildepostregister
følger alltid.

**Presentasjon «Kort sammendrag som første side»** er et uavhengig
valg, ikke en automatisk godkjenningsrapport. Den faste, korte
førstesiden har samme logo, rapport-ID i dokumentbunntekst,
leveranse, arkivskaper/-eier, depot, utførende, dato, lagret teknisk
status og valgt samlet vurdering. Lange felt forkortes bare i
sammendraget; fullstendig grunnlag følger etterpå. Ingen tekniske
tabeller, lange faglige merknader eller innholdsfortegnelse på
forsiden. PDF har eksplisitt sideskift; DOCX har det samme i
dokumentstrukturen, ODT arver fra DOCX. HTML viser samme sammendrag
før detaljrapport og lenkede vedlegg. Resterende innhold er fortsatt
integrert faglig dokumentasjon og valgte vedlegg, ikke erstattet
av en kort vurdering eller automatisk vedtak. Separat Word-mal/
brevprodukt og eventuell journalreferanse/adressering i brevvisning
avklares senere; ikke bruk mottaker som innholdsfilter.
Manifest: `report_front_page` = standard eller summary.

**Standardtekstregister:** gjenbruk samme portable profilformat
(kind report-text) og lokal DWM-datarot. Opprett eller revider
ressurstekst med R-modul, språk, eier og kategori. Velg eksakte
revisjoner eksplisitt for utkastet. I a25 ble kun statiske
tekster bokstavelig som en separat «Valgte standardtekster»-seksjon,
med tittel, modul, eier, språk og revisjon. Dette er ikke en
faglig registrering eller formell beslutning. System-/depottekster
kan registreres her for gjenbruk, men eksisterende systemprofiler
og depotprofiler er fortsatt autoritative for sine felter; ingen
automatisk overstyring. Lokal systemhistorikk er fortsatt uttrekksspesifikk.

Dynamiske felter er deklarasjoner i `{{felt}}` med allowlist:
archive_creator, archive_owner, depot, reviewer, job_id, job_name,
system_name, system_vendor, system_version, report_date og report_id
(a26 legger til technical_status).
Felter i teksten må samsvare med deklarasjonen; ingen kode,
uttrykk, vilkårlig evaluering eller HTML-rendering. Ressurser med
felter kan fra a26 velges med faktisk utfyllings- og bekreftelsesmekanisme (se ovenfor). Standardtekstregisteret
starter uten reelle lokale standardtekster; de kurateres/importeres
fra godkjent materiale. `report_text_resources` fryser hele
valgte ressurskonvolutt og SHA-256; publisering bruker eksakte
forhåndsvisningsbytes og validerer ressursavtrykket. Endring i
registeret endrer ikke allerede valgt/frosset revisjon.

Akseptanse a25: direkte standardomfang uten LEGO, sammenlign rapport
med/uten forside og statisk tekst, revider uten å endre eldre pakke,
verifiser uavhengige formatvalg, utkaststatus, faglig kildegrunnlag,
PDF første side og Word-sideskift. Native Windows/Writer og visuell
akseptanse mot manuelle godkjenningsbrev gjenstår.

## a24 – felles rapportmålbilde og kartlegging R01–R22

**Mål:** Rapportene skal kunne få samme gjennomarbeidede struktur som
manuelt utformede kontrollrapporter og godkjenningsbrev, på tvers av
uttrekk, arkivskaper og system. Bruk standardstrukturer og gjenbrukbare
fagtekster, fyll dynamiske felt fra dokumenterte kilder og la rådgiver
forme saks- og uttrekksspesifikke vurderinger. En eventuell brevvisning
kan ha adressering, dato og journalreferanse, men mottaker velger aldri
faginnhold. Rapporten og et formelt vedtak er forskjellige produkter;
eksport er aldri journalføring eller nytt vedtak.

### Kartlegging av eksisterende innhold og gjenstående gap

R-ID-ene var planreferanser i a24; fra a27 er de koblet til ni aktive kapittelgrupper (se ovenfor).
De grupperer eksisterende og fremtidig innhold i samme motor. Dagens
`summary/parts/findings/tests/sources`, detaljmoduler og A–E beholdes
og brukes fortsatt i den utvidede LEGO-byggeren. «Delvis» betyr at
grunnlaget finnes eller vises i dag, men at standardisert tekst,
gjenbruk, separat modul eller eksplisitt kobling gjenstår.

| ID | Modul i målbildet | Dagens kilde/produksjonsvei | Status/gap |
| --- | --- | --- | --- |
| R01 | Brevhode og mottaker (kun eventuell brevvisning) | Depotprofil: logo, navn, kontakt og ingress; lokal brukerprofil | Delvis; brevets journalfelt/adressering senere, ikke innholdsfilter |
| R02 | Leveranseidentitet | Importert Work-metadata fra info.xml/METS, Work-ID, rapportidentitet, aktører | Eksisterer; revisjonsbundet, obligatorisk |
| R03 | Faglig status og beslutning | Lagret teknisk status, valgt samlet vurdering og formell depotbeslutning, A32-katalog | Eksisterer; skill tilstandene og utkast |
| R04 | Vilkår og oppfølging | Lagret formell beslutning, vilkår, faglige restpunkter | Delvis; gjenbrukbar oppfølgingstekst og eksplisitt bekreftelse |
| R05 | System- og leverandørhistorikk | Systemprofilregister/metadata, `system` detaljmodul | Delvis; versjonert felles beskrivelse og tekstressurs |
| R06 | Lokal systemhistorikk | Innleveringsmetadata, uttrekksspesifikk redigerbar tekst | Delvis; eksplisitte kilder og bekreftet lokal tekst |
| R07 | Driftsperiode | Deklarert/observert periode og lagrede vurderinger, D | Delvis; driftstid må ikke antas fra dokumentdato |
| R08 | Migrering og uttrekksmetode | Leveranseidentitet/metadata og lokale beskrivelser | a28: strukturert eksplisitt kontekst med oppgitt kilde, ingen automatisk utledning |
| R09 | Relaterte uttrekk | Jobbliste og Work-UID; separate uttrekk | a28: eksplisitt relasjon produksjon/HIST/SIARD, ingen automatisk sammenslåing |
| R10 | Leveransens omfang | `summary`, fysisk inventar, leveransemetadata, A | Eksisterer; skille målt, deklarert og ukjent |
| R11 | Samlet arkivinnhold | Noark-hovedtall i lagret rapportmodell, A | Eksisterer; ikke ny Source-lesing |
| R12 | Arkivdeloversikt | `parts`, identitet, periode, lagret fagstatus, B | Eksisterer |
| R13 | Detaljer per arkivdel | B/D, målinger, år, valgte arkivdel-/periodevurderinger | Eksisterer; delvis mer standardisert presentasjon |
| R14 | Årsfordeling | `annual`, lagrede årserier, årsdiagram, A/B | Eksisterer; ikke sett manglende serie lik null |
| R15 | Dokumenter og dokumentversjoner | Dokumentobjekt/-beskrivelse, dokumentinventar, kildereferanser | a28: registrerte versjonsroller med kilde; fysisk/logisk opptelling separat |
| R16 | Filformater og PUID | Verifisert A210 SFG/PRONOM og valgt formatprofil, C/formats | Eksisterer; behold historisk og gjeldende profil separat |
| R17 | Tekniske kontrollresultater | Lagret DWM/Arkade/kontrollkatalog, `tests`, C | Eksisterer; ikke automatisk normativ dekning/godkjenning |
| R18 | Avvik og samlevurderinger | Komplett funnregister, KS-grupper og faglige vurderinger, C/E | Eksisterer; skill kildepost, gruppe og objekt |
| R19 | Depotfaglige merknader | Eksisterende valgte fagregistreringer og vurderingskatalog | Eksisterer; ikke ny parallell merknadsdatabase |
| R20 | Sjekkliste og kontrollomfang | Lagret sjekkliste/METS/krav- og dekningsgrunnlag | Delvis; gjenbruk faktisk dekning, ingen automatisk avkrysning |
| R21 | Kildebelegg og integritet | Kildebinding, SHA-256, rapportgrunnlag og manifest, `sources` | Eksisterer; obligatorisk manifest og grunnlag |
| R22 | Vedlegg og detaljregistre | A–D HTML, komplett HTML/CSV/JSONL, valgfritt E per dokumentformat | Eksisterer; a24 tydelig faktisk plassering og verifikasjon |

### Innholdstyper og frosset rapportkontrakt (plan a25–a28)

| Type | Eksempel | Krav |
| --- | --- | --- |
| Automatisk | Arkiveier, totalt antall filer, år og PUID | Les verifisert lagret evidens, merk kilden og status; ikke fyll med null ved manglende grunnlag |
| Regelstyrt | Standardtekst om dokumentversjoner eller formatprofil, hvis betingelsen er dokumentert | Deklarative navngitte felter og betingelser, versjonert regel og ressurs; ingen kjøring av vilkårlig kode |
| Halvautomatisk | Forslag om lokal systemhistorikk, migrering, restavvik | Vis forslag og kildegrunnlag; eksplisitt faglig aksept/redigering, knytt til uttrekk og revisjon |
| Manuelt | Faglig begrunnelse, vilkår og konklusjon | Utførende registrerer i eksisterende arbeidsflate; formell beslutning krever eksplisitt myndighet og faktisk registrering |

Ressurser: stabile nøkler, revisjon, språk, eier, tekst, tillatte
dynamiske felt og kilde; skille felles systembeskrivelse fra lokal
historikk, standardtekst fra personlig formulering. Profil velger
innhold/moduler/rekkefølge og presentasjon; felles verifisert grunnlag
velger aldri faglig konklusjon. Bruker må kunne avvise, redigere eller
utelate et forslag; ingen usynlig endring av Work. Utkastet fryser
effektiv profil, ressurs-ID/revisjon, faktisk substituert tekst,
aktør, verifisert grunnlagsrevisjon og formatvalg. Nytt grunnlag eller
endret tekst krever ny forhåndsvisning. Ikke omskriv eksportert pakke.
a24 dokumenterer kontrakten; ressursregister i a25, regler og
bekreftelse i a26, utvidet LEGO-profil i a27, leveranserelasjoner i a28.

### Harmonisert presentasjon og vedlegg (implementert a24)

Bruk samme tittelform, rollefelt, faglig konklusjon, kontrollstatus,
omfang, kapittelstruktur, modulnavn og dokumentidentitet i alle formater.
Hovedrapporten skal være lesbar og avgrenset; tunge detaljtabeller hører
i vedlegg, ikke som skjermbilder eller kunstig «grønn tabell» for å få
plass. Standard stil: lys utskriftsflate, logo fra profil, tydelige
overskrifter, repeterte tabellhoder og liggende sider for brede vedlegg.
Alle valgte A–D genereres som HTML-sider og integreres i hvert valgt
dokumentformat. E er alltid komplett separat teknisk register i HTML,
CSV/JSONL; bare inkludert i selve PDF eller Word/ODT når tilsvarende
E-valg er gjort. Det faglige registeret følger egen HTML/CSV/JSONL.
Ingen separate PDF/DOCX-vedleggsfiler. Dokumentoversikt før
innholdsfortegnelsen sier nøyaktig hvilke integrerte vedlegg som følger;
hoved-HTML opplyser samme plassering per valgt dokumentformat og
forhåndsvisning viser lesbare navn uten å endre relative filstier.
`report_annex_layout` i det frosne manifestet beskriver faktiske
A–D-filer og E-register samt integrerte ID-er per dokumentformat.
Semantisk kontroll før publisering sammenholder med faktisk inventar
og effektive E-valg. Eldre manifest uten feltet forblir lesbare.

### Akseptanse a29 (planlagt)

To relaterte Noark 5-uttrekk (produksjonsbase og HIST) migrert gjennom
samme migreringsverktøy, med tilhørende SIARD-uttrekk av opprinnelig
database: dokumenter faktisk relasjon/metode og produksjons-/arkivversjoner
der dette er kildebelagt. Gjennomgå utkast mot manuelt utformede
godkjenningsbrev, uten å legge virkelige saks-/persondata i repo.
Verifiser likt innhold i alle valgte dokumentformater, relevante moduler
og standardtekster, korrekt vedleggsside, profilgjenbruk med annet
uttrekk, manglende/konfliktende metadata, faktisk faglig beslutning,
frosset rapport, visning/utskrift og personvern. Full test.bat og
native Windows/Writer-verifisering kreves.

## a23 – ODT og midlertidige mapper

ODT krever fortsatt lokal LibreOffice. Foretrekk soffice.com på Windows
der dette er tilgjengelig. Konverter med separat privat profil; vent
avgrenset på stabilt gyldig ZIP-arkiv og kort på eventuell profillås.
Ikke endre brukerens ordinære LibreOffice-profil eller avslutt andre
Writer-prosesser.

WinError 145 (mappe ikke tom) og midlertidige delings-/tilgangsfeil
ved sletting av private rester er ikke rapportgenereringsfeil.
Prøv flere ganger innen avgrenset tid. Legg vedvarende rester i lokal
oppryddingsjournal, med ny bakgrunnsretry og retry ved neste Qt-start.
En eksplisitt forlatt mappe med verifisert fysisk identitet kan ryddes;
ingen skanning av rapportmål eller sletting av publisert pakke.
Generering verifiserer rapportens manifest og publisering flytter
eksakt pakke atomisk før staging ryddes. Reelle genereringsfeil og
avbrudd skal fortsatt rapporteres. Ingen ny godkjenning eller endret
Work. Ved vedvarende lås utsettes sletting; native Windows-akseptanse
av denne feilen gjenstår.

## a21 – kildebasert rapportkontekst

Bruk valgt jobbs eksisterende importerte DIAS/METS-sidecar i Work
(`metadata/depot_metadata.json`), ikke ny import ved åpning. Kuraterte
`current`-felt har forrang, deretter entydige importerte felt og kanonisk
identitet. METS PRESERVATION er depot, ikke rapportmottaker. METS CREATOR
er metadataforfatter, PRODUCER er produsent, og ARCHIVIST er
arkivansvarlig; sistnevnte kan bare foreslås som arkivskaper når ingen
eksplisitt identitet er tilgjengelig, med synlig rollekontroll.
Arkiveier hentes fra IPOWNER. System og versjon beholdes.
Leveranseinformasjon kan foreslås som lokal historie; faglig kontroll av
egnethet kreves. Rapportparametere kan korrigeres uten endring i Work.
Registrert metadataavtrykk i manifest verifiseres før generering og
publisering; endret grunnlag krever ny forhåndsvisning.

Utførende kommer fra komplett lokal DWM-brukerprofil. Sammenlign
leveransens depot, brukerens organisasjon (inkludert eksplisitt kortnavn)
og valgt depotprofil. Avvik må bekreftes. Ingen automatisk depotbeslutning.
Generelle systembeskrivelser arves fra eksisterende systemprofilregister.
Automatisk treff krever entydig ID/navn; eksplisitt valg huskes per
Work-UID og systemidentitet. Masseimport: JSON med
`model: dwm.system-profile-register.v1` og `profiles`, en liste av
eksisterende portable systemprofil-konvolutter (a11); valider alle før
brukeren bekrefter overskriving. Ingen lokal historikk i generell
profil. Adapter til faktisk sentralt registerformat avklares når det
foreligger; ingen automatisk oppslagstjeneste.

Standard mål er `repository_operations/report` parallelt med `dwm` i
leveransen. Opprett bare denne standardforelderen ved rapportgenerering
etter eksisterende målbeskyttelse. Alternativt velges en eksisterende,
sikker mappe. Ingen eksport under Source, AIP eller Work, ingen
overskriving av rapportpakker. Konfigurerbart mappenavn er senere arbeid.

## a20 – gjeldende kontrakt for ny rapport

Rapporten settes sammen etter faglig innhold, ikke etter mottaker.
Arkivskaper, arkiveier, arkivdepot og utførende (tester/elarkivar/rådgiver)
er kontekstfelt, ikke mottakerroller eller dokumenterte signaturer.
Én rapport per generering. Faglig utvalg og LEGO-moduler bestemmer
innholdet; ingen automatisk deling, skjerming eller vedtaksendring.

| Bestanddel | Kontrakt |
| --- | --- |
| Profil | Enkel/Medium/Full, depotidentitet, valgt topp/ingress, hoved- og detaljmoduler, vedlegg, format; samme effektive variant i manifest og eksport. |
| Faglig utvalg | Én inkluderingsavkrysning per vurdering. Historiske KS/depot-flagg tolkes som union; begge av betyr ikke valgt. Kildepost og revisjon beholdes. |
| HTML | Alltid, én inngang, obligatoriske identitets-/statusfelt og komplett teknisk funnregister. |
| PDF, DOCX, ODT | Uavhengige valg. PDF/DOCX uten Writer. ODT bruker eksisterende LibreOffice-kall; manglende Writer påvirker ikke andre valg. |
| LEGO | Vedlegg A–D selvstendige; E i PDF og/eller redigerbart dokument bare ved aktuelle formater. |
| Publisering | Ett manifest, samme verifiserte bytes som forhåndsvisning, revisjonskontroll, ingen overskriving av mål. |

Depotprofilen har nye faglige nøkler `faglig:short/medium/full`.
Gamle varianter beholdes for import og eksplisitt kopiering. Dersom
én gammel variant finnes (eller alle gamle varianter på nivået er like),
kan den brukes som kompatibel standard; motstridende varianter gir
nøytral standard inntil uttrykkelig kopiering. a11-profiler har egne
LEGO-valg. Profiler inneholder ikke jobbspesifikke aktørverdier.

Ved profilvalg uten tilgjengelig Writer fjernes ODT bare fra øktens
valg og en forklaring vises. Et eksplisitt nytt ODT-valg uten Writer
gir feil før oppbygging. DWM_LIBREOFFICE kan peke på portabel
soffice; samordning med SIARD Workflow Manager er senere arbeid.

Avsnittene nedenfor er historiske kontrakter for eldre rapportpakker;
mottakerstyrt generering gjelder ikke den aktive a20-rapportdialogen.

## a12 – depotprofil og legoprinsipp (erstatter a11 som primærmodell)

Depotprofilen eier organisasjonsidentitet, bred og kompakt rasterlogo,
footer og opptil ni rapportvarianter (KS/depot/intern × Enkel/Medium/Full).
Default i rapportprosessen er låst, men jobbens valg kan endres. Kopier
til egen depotprofil for lagring av lokale standarder. Eldre a11
rapportprofiler kan benyttes eller kopieres eksplisitt; ingen automatisk
migrering eller sletting. Import/eksport bruker samme typede konvolutt
med kind `depot`, to logoer i base64, ingen lokale logostier eller jobbdata.

| Område | Innhold |
| --- | --- |
| Header/topp | Logo, tittel, rapport-/teknisk status, organisasjonsfelt etter headerstørrelse |
| Ingress | Ordnet utvalg: jobb, avsender/mottaker, formatprofil, funn/oppfølging, valgt samlet vurdering, ansvar; valgfri standardtekst og kontrollert terminologi |
| Hoveddokument | Eksisterende hovedmoduler og særskilte detaljmoduler |
| Vedlegg | Uavhengig A–D; E i PDF og/eller DOCX/ODT |
| Alltid | Identitet, utkastmerking, valgt faglig grunnlag, komplett funnregister, manifest |

Profilen er presentasjon, ikke vedtaksdata. Termvalg endrer ikke lagret
status, mottakervalget eller tekniske resultater. Standardtekst må
ikke inneholde jobbspesifikke opplysninger. Intern pakke bruker én
intern variant for begge rapportene, mens mottakeravgrensning beholdes.

Profilbyggeren viser eksempel med valgt logo og ingress, uten Work.
Faktisk rapport testleses i rapportprosessen (frosne midlertidige filer)
før eventuell eksport. Manifestet binder effektivt profilvalg, revisjon
og logoavtrykk til de faktiske eksporterte filene.

## a11 – lagrede rapportprofiler

Rapportheader, hovedmoduler, detaljmoduler, formater og PDF-vedlegg E
er selvstendige byggeklosser. Standardprofiler er uforanderlige:

| Profil | Header | Hovedmoduler | Detaljer | Formater |
| --- | --- | --- | --- | --- |
| Kort | Kort | Uttrekk, avvik | System | HTML/PDF |
| Middels | Middels | Alle | Alle | HTML/PDF/DOCX/ODT |
| Full | Full | Alle | Alle | HTML/PDF A–E/DOCX/ODT |

Velg profil og tilpass avkryssinger; Lagre som gir egen profil fra
det aktuelle oppsettet, inkludert depotnavn og normalisert innebygget
logo. Standardprofiler lar allerede valgt depotnavn/branding stå.
Bruk valgt som standard under Profiler gjelder aktuell rapporttype
ved neste dialogåpning. Ingen automatisk lagring av endringer.
Mottakertype, faktisk mottaker, målsti, system-/lokalhistorie,
faglige vurderinger, katalogrevisjon og Work følger ikke rapportprofil.
Identitet, utkastmerking, faglige valg, funnregister og manifest følger
fortsatt alltid. Faktiske modulvalg står i manifest.

Lokale egne rapportprofiler ligger i per-bruker appdata
(`report-profiles/<navnehash>.json`). Profilutveksling: JSON
`dwm.portable-profile`, heltallsversjon 1, eksplisitt kind
`report` eller `system`, navn og validerte data. Maks 4 MiB
profilfil; PNG-logo renses og avgrenses med samme rasterfunksjon som
rapportmotor. Ingen filstier eller kode fra import. Ukjente felter,
moduler, versjoner og typer avvises. Import/erstatning/sletting krever
eksplisitt bekreftelse. Systemprofilutveksling bruker eksisterende
QSettings-register, med generell beskrivelse, systemnavn og
leverandør (ID/navn som profilnøkkel). Lokal historie ekskluderes.
Portabel konvolutt er utvidelsespunkt for andre profilkategorier,
ikke generell eksport av alle appinnstillinger ennå.

Generer og eksporter bruker fortsatt samme private frosne pakke,
mottakervarsel, SHA-verifisering og eksplisitt eksportbekreftelse;
brukeren trenger ikke lese forhåndsvisningen først. Ingen automatisk
deling eller vedtak. Forhåndsvisning er fremdeles tilgjengelig.

## a10 – lesbar hovedrapport og samlet faglig status

HTML-format/datalenker følger identiteten; hovedvurdering før innholdslisten.
Nummererte kapittel- og underkapittelankere beholdes. PDF, Word og Writer
beholder egen dokumentinnholdsfortegnelse; ledsagerfilreferanser står før
trykk-TOC i stedet for som avslutning på hovedrapporten. Manglende oppgitt
systemnavn/leverandør markeres eksplisitt, uten å utlede dem fra fritekst.

Merknader/depot viser nå samme A12/A13-kildeenheter som rapportene. Flere
kilder i én samlevurdering er ikke ekstra arkivobjekter; aktuell medlems-
og mottakertelling kan avvike fra opprinnelig pulje. Råregistre og manifest
beholdes uendret. Ingen automatisk teknisk eller faglig godkjenning.

Praktisk a9 medium depot: HTML/PDF/DOCX/ODT med logo, alle 14 manifest-
oppføringer og lokale HTML-ankere verifisert. Dokumenter er lesbare.
Funn om sideflyt og manglende profilmetadata adressert i a10; native
Windows-visning og ny eksport fra faktisk Work må prøves på nytt.

## a9 – detaljmoduler, restpunkter og avstemming

Funnstatus i hovedrapporten viser norsk etikett og opprinnelig statuskode i parentes. Datagrunnlagslenker vises én gang under innholdslisten.

Detaljmoduler velges i tillegg til A–D: system/historikk, fysisk
dokumentinventar, årsvolum, periodegrunnlag, filformat/PRONOM. De virker
innenfor valgte hovedmoduler. Systemidentitet i den grunnleggende
kildebindingen og tekniske kildeposter i registeret er fortsatt bevart.
Manifestet dokumenterer både hoved- og detaljvalg. Vedlegg D utelates
når periodegrunnlaget er fravalgt. Hovedrapportens konklusjon,
samlevurderinger, fullstendige fag-/funnregistre og manifest følger alltid.

Vis antall uvurderte og derav oppfølgingskrevende og eksplisitt
ikke-oppfølgingskrevende separat. Samordning krever lik kildefil,
kontrolltema, verdi, antall og eksakt linjepopulasjon. Vis også allerede
vurderte og helt uvurderte samsvar; dette er kun et faglig arbeidsgrunnlag.
G-referanser kobler til valgt samlemerknad; kopi av individuelle råposter
beholdes. Avstem fire volum mot hovedtall; ufullstendige årsserier
skal ikke omtolkes til null. HTML har nummerert kapittel-/understruktur.
Utkaststatus, mottakeravgrensning og uendret frosset eksport består.

## Legoprinsippet – mottakertilpasset rapportkomposisjon

Én felles kildebundet rapportmotor, ikke én ny rapportmodell per format.
Bruk eksisterende frosset A23-pakke, A13-funn og A32 valgt faginnhold.
Rapporttype og faktisk mottaker er forskjellige felt. Depotlogo er lokal,
frivillig PNG/JPEG; renset raster frosset i hoved-HTML, PDF, Word og ODT, hash
i manifest. Ingen ekstern URL eller filsti i rapporten.

| Byggekloss | Hovedrapport | Detaljplassering |
| --- | --- | --- |
| Identitet, depot, mottaker, arkiveier, dato, versjon, status | Alltid | ID i alle HTML-sider og dokumentbunntekst |
| Samlet faglig vurdering | Før tekniske detaljer | Valgt A32-vurdering, ikke nytt vedtak |
| Systembeskrivelse, lokal historikk | Hvis oppgitt | Generell profiltekst kan gjenbrukes; lokal historie er uttrekksspesifikk |
| Uttrekk, volum og inventar | Hovedtall når valgt | A – statistikk, årsserie og diagram |
| Arkivdeler og perioder | Samlet volumsammenligning og periodestatus når valgt | B – hver arkivdel; D – datoer, periodegrunnlag |
| Samlevurderinger og restpunkter | Valgte merknader og åpne kildeposter | C – kontroller og full formatoversikt |
| Teknisk validering | Status alltid; detaljer når valgt | C – kontrollgrunnlag |
| Fullstendig kildepostregister | Lenke, alltid uavkortet | HTML/CSV/JSONL; E valgfritt i PDF |
| Fagregister | Valgte merknader og vurderinger | HTML/CSV/JSONL |
| Integritet | Rapportidentitet og ev. kildebelegg | Manifest med SHA-256, alltid |
| Intern samleside | Kun komplett intern pakke | Separate mottakerinventarer, aldri samlet ekstern sending |

Modulvalg i eksisterende dialog: `summary` (A), `parts` (B/D),
`findings` og `tests` (C dersom minst ett er valgt), `sources`
(kildeseksjon). E er et separat PDF-valg. ODT og DOCX benytter samme redigerbare innhold. ODT genereres lokalt via LibreOffice Writer med separat midlertidig profil; install.bat installerer ikke LibreOffice. Automatisk søk i PATH og vanlige Windows-installasjonsmapper; DWM_LIBREOFFICE kan angi full sti til soffice. Kontroller innholdsfortegnelse og layout i Writer. Detaljregistre, utkaststatus,
valgt faglig vurdering og manifest fjernes ikke av presentasjonsvalg.
Kort/middels/full styrer identitetsdetaljer, ikke tilgang eller faglig
innhold. KS viser KS-innstilling separat fra lagret depotbeslutning;
depot viser KS-innstilling bare når faktisk registrert. PDF har stående
hovedrapport og liggende utvalgte vedlegg; Word er redigerbart og native
TOC oppdateres med F9, ikke antatte sidetall. HTML er komplett navigerbart.
Intern pakke er ikke anonymisert; faktisk mottaker og skjerming må
kontrolleres før deling. Ingen modul endrer Source, Work eller teststatus.

## v0.3.2-a7 – endelig mottakerinventar og lesbarhet

A23 fryser ferdige HTML-, A–D-, PDF- og DOCX-filer før de interne
A51-delingsoversiktene revideres. Delingsoversikten inneholder bare eksakt
mottakerallowlist, inkludert alle detalj-/fagregistersider. Den felles
manifestfilen, index, andre mottakerfiler, rapportgrunnlag og guider inngår
ikke i handoff-listen. A23 verifiserer både endelig manifest og semantisk
mottakerinventar ved forhåndsvisning og eksport; ingen automatisk deling.
A32 oppdaterer også sine guider etter faglig kontekst. Handoff-oversikten
er en lokal inventaroversikt, ikke en ny selvstendig pakke eller anonymisering.

HTML har navigasjon, seksjonsankere og tilgjengelige dokumentformater;
internt index viser begge mottakere og kontrollgrunnlag. Kort header,
middels (system-/arkiveieridentitet) og full (inkl. eksakt rapport- og
katalogbinding) endrer bare presentasjon. Systemprofil lagrer eksplisitt
generell beskrivelse/navn/leverandør lokalt; lokal historikk lagres ikke
i profilen. Eldre tekstprofiler krever særskilt gjennomgang. Felt er
oppgitte opplysninger, ikke ny kanonisk metadata.

PDF/Word har stående hoveddel og liggende vedlegg med sideskift; brede
arkivdeltabeller i hoveddelen deles med identifiserende kolonne gjentatt.
Rapport-ID og sidetall i bunntekst. PDF har faktiske TOC-sidetall;
Word beholder native TOC-felt og redigerbare diagrammer. Faktisk Word-
paginering avhenger av renderer og redigering; oppdater F9, ikke beregn
fiktive sidetall. E er fortsatt valgfritt PDF-vedlegg. Ingen nye avhengigheter.
Native Windows/Word og full test.bat er åpen.

## v0.3.2-a6 – RAP-01–12

Begge mottakerløp bruker felles presentasjon og rapport-ID (målmappens navn),
genereringstidspunkt, DWM-versjon og rapportrevisjon. Identitet fryses i manifest.
HTML har ett samlet navigasjonsfelt. PDF har TOC foran faginnholdet og
årsdiagram med fargeforklaring; Word har native redigerbare diagrammer med
innebygde XLSX-data, vektede kolonner og felt for innholdsfortegnelse (F9).
PDF E viser alle kildeposter med G-referanse til fellesmerknad; individuelle merknader
beholdes. Ingen kildeposter fjernes eller omklassifiseres.

Fysisk dokumentinventar er bare et tidligere verifisert A210/Siegfried-omfang,
ikke en ny opptelling. Valgt PRONOM-profil viser komplette observerte PUID-grupper
separat, også aksepterte grupper, med hash og observasjonstall. Manglende grunnlag
markeres. Jobbnavn og rapportert/observert periode vises separat fra vurderingen.

Systembeskrivelsen kan hentes/huskes eksplisitt under selvvalgt lokal systemprofil.
Beskrivelsen er ikke kanonisk metadata; den kopieres til utkastet etter brukerens valg.
Ikke lagre sensitive opplysninger i lokale gjenbruksprofiler.
Native Windows-akseptanse gjenstår.

## v0.3.2-a5 – begge mottakere

Hovedrapporten viser mottaker/avsender, systemidentitet, valgfri
systembeskrivelse for rapportutkastet, valgt uttrekksvurdering og
eventuelt konfliktvarsel før kontrollstatistikk. Vedlegg A–D er separate
mottakerfiler, lenket øverst i ny fane. Faglige valg og underliggende
kildeposter står separat; ingen ny kontroll. Vedlegg C viser inntil 100 valgte
individuelle funnvurderinger med eksplisitt totaltall; det komplette registeret
følger alltid pakken. HTML-forhåndsvisning og
rapportfiler fryses før eksplisitt eksport.

PDF har bokmerker, klikkbar innholdsfortegnelse, sidetall og løpende
sideflyt. Valgfritt E viser alle tekniske kildeposter kompakt, ellers
følger komplett HTML/CSV/JSONL-register separat. Vedlegg E har en eksplisitt kapasitetsgrense på 10 000 kildeposter / 32 MiB råregister; over grensen avvises utkastet uten avkorting, og komplett separat register er alternativet. Word har klikkbare relative lenker til følgefilene, redigerbare
tabeller, gjentatte tabellhoder, sidetall, native TOC-felt som oppdateres
i Word og dokumentmetadata. Hovedbegrunnelsen gjentas ikke i dokumentet;
tekniske kildebelegg beholdes. Aktive PDF/Word bruker eksisterende lxml
og reportlab/python-docx; eldre eksport med BeautifulSoup er uendret.
Windows-visning, utskrift og full test.bat inngår i praktisk akseptanse.

## v0.3.2-a4 – mottakerrapport

HTML-hovedrapporten har vedlegg A–D øverst, åpnet i ny fane, valgt
uttrekksvurdering før kontrollstatistikk og fellesmerknader med kildeproveniens.
Vedlegg C viser tekniske kildeposter per kontroll, ikke unike objekter.
Valgfrie samlede PDF og DOCX inneholder hovedrapport og tilgjengelige vedlegg
samt valgt fagregister, med sideskift; komplette detaljer og CSV/JSONL
beholdes separat. Word benytter tabeller, ikke HTML-diagrammer.
PDF krever reportlab og BeautifulSoup; DOCX krever python-docx og BeautifulSoup.
Filene genereres før manifest og verifisering, og eksporten kopierer nøyaktig
forhåndsvisningspakken. Ingen automatisk sending. Native PDF-visning må testes
på Windows; Word åpnes eksternt etter eksplisitt valg.

A15 etablerer en felles retning for rapport-output i Data Workflow Manager.

## Bruk

Arkade 5-analysen kan eksporteres direkte fra analysevinduet med
`Generer rapport...`.

Fra `Resultatvisninger -> Ekstern evidens` kan alle importerte Arkade 5-
analyser eksporteres samlet med `Generer alle rapporter...`.

Brukeren velger output-mappe. Sist brukte rapportmappe huskes som
`last_report_output_dir`, slik at neste eksport starter samme sted.

## Formater i a15

Hver Arkade 5-analyse genererer:

- HTML: selvstendig, lesbar rapport for praktisk bruk og utskrift.
- JSON: strukturert sidecar med samme analysegrunnlag og proveniens.

Rapportnavnet inneholder Arkade testdato og import-ID.

## Videre retning

Rapport-output er lagt i `noark5_workflow/reporting/` slik at andre DWM-
rapporter senere kan bruke samme output-mekanisme. Målet er at brukeren skal
kunne velge ønskede rapporttyper og generere dem samlet til én valgt output-
mappe, uten å lete etter resultatfiler i Work-strukturen.
