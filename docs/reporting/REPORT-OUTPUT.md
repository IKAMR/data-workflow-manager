# Rapport-output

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
