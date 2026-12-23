# DWM – detaljnavigasjon og innsyn

## a34 – hovedtall til arkivobjekt og faktisk forekomst

Dobbeltklikk på et hovedtall i steg 6 åpner riktig objekt-/filspesialist
i samme valgte omfang. Enkeltobjektet velges automatisk i lista; flere
objekter vises sidevis. Metadata og hierarki bevares; A48 åpner XML og
A52 en eksplisitt verifisert kopi av dokumentet på dokumentobjektnivå.
Ingen ny kontroll; ved behov klargjøres eksisterende Work-indekser.
Filregister på tvers av PUID er lesemodus. Kun eksakt kildekoblet
dokumentobjekt åpnes fra en fysisk fil.

Fra standardverdifunn: M-ID → referanseversjon → ekstra observert verdi
→ forekomster → eierobjekt. Velg eksakt nivå/feltsti når flere er mulige.
Eierlinje og system-ID brukes sammen med attestert XML-hash, ikke
system-ID alene. Ved flertydig eier eller manglende kilde vises liste/
forklaring, aldri en automatisk påstått entydig kobling. Tilbake til
steg 6 skal bevare valgt rad, område og filter.

## a32 – konkret kildeinnsyn fra trinn 6

Dobbeltklikk/Enter på gruppen åpner medlemseleksjon når flere kildeposter
finnes; én kildepost åpner direkte innsyn. Vis lagrede sammenligninger og
Arkade-kontrollområder for oppsummeringsrader. Velg XML-linje for
eksisterende XML-innsyn, system-ID for eksakt objekt, M-ID for katalog og
observert verdi for forekomstvisning. PUID leder til etablert formatvisning.
Bruk dokumentert, eksakt Work-/Source-binding. Manglende evidens skal
forklares; ingen kontroll startes på nytt. Ved behov og eksplisitt bekreftelse
kan eksisterende arbeidsindeks klargjøres i Work.

## Radaktivering og faglig navigasjon (a12)

Enkeltklikk markerer og viser detaljer. Dobbeltklikk på en entydig rad med
definert mål åpner eksisterende relevante arbeidsflate; ingen ny kjøring,
ingen automatisk faglig vurdering. Bruk stabil raddata, respekter omfang,
jobb, kilde/revisjon og retur. Sperret eller uentydig mål forklares. Ikke
gjør redigerbare felt eller avkryssing om til navigasjon. Trinn 5: venstre nivå
1–8 åpner strukturorientert gjennomgang med eksplisitt nivå/hele uttrekket,
9 åpner PUID; høyre arkivdel åpner som før avgrenset nivå 2. Dette er første
implementasjon; Enter og øvrige tabeller kartlegges før endring.


## Indekskvitteringer og feildetaljer (v0.3.0-a35)

Markert jobb vises i detaljpanelet uavhengig av kryss for etterarbeid.
Kvitteringslesing bruker Qt-vinduets native eiermetode selv om
indeksdialogen har en hovedvindureferanse med samme navn. Ved feil
vises fase, teknisk melding og forsøks-ID. Applogg fra indeksvindu
eller leser velger samme forsøks-ID og INDEX_RECEIPTS; fjern filtrene
for øvrige hendelser. Hovedvinduets Applogg nullstiller filtrene.

Detaljpanelet viser lokal stack med fil, funksjon, linje, årsakskjede
og tekniske detaljer. Kopier feildetaljer krever gjennomgang av
lokal tekst; rålogg viser til loggsegmentet (kan omfatte andre forsøk).
Standard lokal eksport er tillattfeltbasert og pseudonymisert.
Eksplisitt valgt råhendelse forhåndsvises før lokal eksport. Ingen
automatisk deling. Native visnings- og lukkingsakseptanse gjenstår.

## Indekskvitteringer og lokal Applogg (v0.3.0-a34)

Indekskvitteringer viser status straks knappen behandles. Ved opptatt
indeksarbeider gir knappen en synlig sperreforklaring, ikke ny lesing.
Klikk på et sperret opphavsvindu henter det eide undervinduet frem.
Ved import-, oppstarts-, protokoll- eller annen programfeil vises feilmelding
med fase; avbrudd er et eget utfall, ikke programfeil. En godkjent
A280-forhåndskontroll endres ikke ved lesing eller avbrudd.

**Applogg** finnes i hovedverktøylinjen og under Vis samt i indeksvinduet
og kvitteringsleseren. De to siste inngangene filtrerer på INDEX_RECEIPTS;
fjern operasjonsfilteret for alle lokale apphendelser. Vinduet er
ikke-modalt og hovedvindueid, kan oppdateres uten Work-/Source-oppslag,
viser nyeste 500 poster og gir tilgang til lokal loggmappe. Kontekstlogg
for kjøringer og deljobber er fortsatt separat inngang til samme
logggrensesnitt. Lokale logger kan inneholde interne opplysninger.
Praktisk Windows-akseptanse gjenstår.

## Historiske indekskvitteringer (v0.3.0-a33)

Indekskvitteringer åpner separat, ikke-modal lesedialog med de samme
tidskortene som andre indeksoperasjoner. Oppstart, Work-binding,
listing og kvitteringslesing har egne faser. Ved lang stillstand eller
ingen målte enheter er målekort/fremdriftsmarkering nøytral. Avbryt og
lukk stopper bare den isolerte leseren; lukkingen bekreftes først ved
faktisk prosessavslutning. Ingen ny statuskontroll, endring av
avkrysning/godkjent preflight eller kjøreplan. A280-start må fortsatt
revalidere grunnlaget; A270 skal ikke velges automatisk.

Velg eksplisitt lagret A270-kvittering; rapportrevisjonen vises lokalt
i forhåndsvisningen, tydelig merket historisk. Manglende mappe eller
diagnostikk og ugyldige/utelatte oppføringer forklares. Eksport
reproduserer bare a30s tillatte tekniske felt. Øktdiagnostikk inkluderer
lesefasenes tid og utfall, også ved avbrudd før første signal.
Gjentatt åpning/lukking og blokkert leser inngår i native Qt-regresjon;
praktisk Windows-akseptanse gjenstår.


## Indeksstatus, preflight og øktdiagnostikk (v0.3.0-a32)

Åpne indeksstatus uten avkryssing. Dersom alle jobbene har tidligere
observasjoner vises disse straks, tydelig merket historisk; ellers
starter full lesende statuskontroll. Oppdater status alle utfører ny
verifisering. Radvalg viser detaljer, avkryssing velger etterarbeid.
A270 Metadatasøk er uavhengig av A280 Dokumentfulltekst; Åpne Innsyn
verifiserer registrert grunnlag og åpner skrivebeskyttet, aldri automatisk
indeksbygging.

Forhåndskontroll valgte beregner ressursanslag i en egen eid arbeider i
samme vindu. Den leser ikke dokumenttekst og starter ingen indeks.
Tidskort øverst skiller arbeidersignaler fra nye målbare arbeidsenheter;
total/prosent gjelder aktuell fase, ikke hele jobben. Ved avbrudd
eller X forblir vinduet i ventetilstand frem til arbeideren er avsluttet.
En blokkert operativsystemlesing kan forlenge ventetiden. Når den har
sluttet, er ny forhåndskontroll mulig uten å starte hovedkontroll.

Eksporter øktdiagnostikk gir lokalt JSON med allowlistede fasekoder,
tidsmålinger, aggregater og utfall fra de siste 20 operasjonene i
appøkten; ingen fritekst, filsti, jobb-ID, hash eller arkivinnhold.
Indekskvitteringer er den eksisterende separate eksporten. Gjennomgå
diagnostikk før eventuell ekstern deling. Lagres ikke automatisk.

**Arbeidsgrunnlag:** v0.2.7-a44, `dev-0.2.7-alpha`, commit
`ae2c2c40043925026a2ee4d80e690974372988bb`. 2026-12-04.
Dette dokumentet er et tillegg til dokumentasjonsdelta rev3 og et varig
kravgrunnlag for en egen utviklingsoppgave. Det skiller kodeverifisert
navigasjon i a44 fra ønsket funksjonalitet. Ingen GUI-endring er implementert
ved denne dokumentasjonsleveransen.

Se [faglig kontroll og rapportering](../quality/NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md),
[GUI-ToDo](../plans/GUI-TODO.md) (GUI-015) og
[GUI-arkitektur](GUI-ARCHITECTURE-V020.md). Analyse og Resultatvisninger
beholdes som komplementære perspektiver. Dette er en navigasjonskontrakt for
den aktive Qt-applikasjonen, ikke en bestilling om å avvikle eldre visninger
eller introdusere en ny resultatmotor.

## Status etter a53 og prioritering i a54 (2026-12-05)

NAV-01–54 nedenfor beholdes som historisk a44-inventar og bindende
akseptansekart. Baseline for videre arbeid er pushet a53
`a8c85ab59a5475eeeff65983b12bd2be0a083691`. Ikke merk alle NAV-punktene
ferdige ut fra en implementert komponent eller bestått samlet test.bat.
A45/a48 har første felles jobb-/deljobb-/kjøringsdetaljer og detaljviser;
a46–a51 har utvidet metadata, forekomster, M-ID, vurdering og rapportvalg;
a52/a53 har første Innsyn og separate objekt-, rot-XML- og dokumentsøk.
Full paritet og praktisk akseptanse gjenstår. Følg GUI-ToDo og faktisk
aktive Qt-ruter, ikke bare historiske signalkoblinger.

### Innsyn og indeksering – konkretisering av eksisterende NAV-punkter

| NAV-gruppe | Videre krav i a54 |
| --- | --- |
| NAV-01–08 | Synlig indeksstatus i begge modi og per planlagt/faktisk deljobb. Start/Fortsett/Avbryt er eksplisitte handlinger; detaljer viser kilde, omfang, dekning, målt tid/plass og estimert restarbeid. Ingen endring av ferdig kontrollstatus. |
| NAV-19–21 | Felles søkefelt og kildeavkryssing for arkivstruktur/metadata, løpende/offentlig journal, endringslogg og dokumentinnhold. Vis hvilken indeks og revisjon hvert treff kommer fra. Gå til faktisk objekt/forekomst/XML-linje når entydig. |
| NAV-22–24 | Dokumenttreff viser dokumenttittel, arkivdel, saksnummer, journalpost og utdrag der kjent; filreferanse og integritet i detaljer. Direkte Vis dokument, Les indeksert tekst og Vis i arkivstruktur. Flere eksakte dokumentreferanser krever valg; manglende kobling vises. |
| NAV-50–54 | Forhåndskontroll av inventar, tids- og lagringsbehov samt validerte ressursgrenser i Setup; vis årsak til sperret eller deaktivert søk, Kilde og integritet, logg og diagnostikk uten å fortrenge hovedinnhold. |

Ett søk er en lesing, ikke en indeksjobb. Skill metadata-/delstrengssøk
fra dokumentordsøk/eksakt frase, og objekt-, forekomst- og dokumentantall.
Filter brukes bare når avgrensningsgrunnlag kan verifiseres. Ved manglende
eller delvis indeks vis faktisk dekning, ikke falskt nulltreff. Ved aktiv
eller uavklart indeksoppdatering vis hvorfor søk eventuelt er sperret;
bevar søkeord, marker utdaterte treff og gi tydelig nytt søk. Enter i
søkefelt utløser bare søk, aldri Source-filvelger eller Start/Fortsett.
Tilbakeflyt bevarer jobb, kildevalg, filter, søk, sortering, side og rad.
Bruk samme verifiserte dokument-/XML-kopiruter og felles detaljviser.
Kravene konkretiserer NAV-01–54, ikke 54 nye eller parallelle dialoger.
Se [GUI-028–034](../plans/GUI-TODO.md) og [Dokumentfulltekst og indeksering](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md).

## 1. Hovedprinsipp

Et element som representerer underliggende informasjon skal ha en
forutsigbar, synlig vei til denne informasjonen. Det gjelder like mye en
jobb eller historisk deljobb som en arkivdel, en opptelling, en metadata-
verdi, en dokumentfil, et kontrollfunn eller en faglig vurdering.

Operatøren skal kunne gå fra oversikt til eksakt grunnlag, se sammenhenger,
vurdere innholdet og gå tilbake til samme oversikt uten å måtte lete opp
jobben, arkivdelen, kjøringen eller funnet på nytt. Verken en lang tooltip,
en rå JSON-dump eller en åpning av hele Work-mappen er i seg selv en
tilstrekkelig detaljvisning.

### 1.1 Felles handlingsmønster

| Handling | Ønsket betydning |
| --- | --- |
| Enkeltklikk på rad | Velg element; oppdater relevant sammendrag/detaljpanel der det finnes. Ingen omkjøring eller faglig lagring. |
| Dobbeltklikk på vanlig rad/celle | Åpne detaljene til nettopp dette elementet, eller gå til direkte underliggende objekter når raden representerer en gruppe/hierarkisk forelder. |
| Enter på valgt element | Samme primærhandling som dobbeltklikk når en liste-/tabellrad har fokus. I søke- og redigeringsfelt beholdes feltets naturlige Enter-handling. |
| Synlig knapp «Detaljer…» eller «Vis …» | Samme funksjon med eksplisitt mål, også for brukere som ikke kjenner dobbeltklikk. |
| Høyreklikk / kontekstmeny | Samme primærhandling øverst; alternative relevante handlinger, f.eks. Vis logg, Vis resultater, Vis kilde, Faglige vurderinger, Kopier referanse, Åpne mappe. |
| Ekspanderingspil i tre | Utvid/skjul undergrener uten å åpne et ekstra vindu. |
| Boble (💬 n / ↳ 💬 n) | Åpne kildebundet historikk for direkte/relaterte faglige registreringer. Status og omfang fremgår av teksten, ikke bare ikonet. |
| Tilbake / Lukk | Returner til samme jobb, omfang, filter, søk, sortering, side og markerte element så langt disse fortsatt er gyldige. |

**Ingen handling skjules bak kun dobbeltklikk.** Bruk korte beskrivelser og
tooltips, tastaturnavigasjon og et tilgjengelig navn. Et detaljpanel kan være
tilstrekkelig for en liten opplysning; et større grunnlag skal kunne åpnes i
eget vindu. Gjenbruk samme detaljkomponent fra ulike innganger der det er
praktisk. Unngå et nytt vindu for hvert enkelt valg.

### 1.2 Unntak og sikkerhet

- Dobbeltklikk på avkryssingsfelt, stoppknapp, drahåndtak, splitter,
  tabelloverskrift eller andre dedikerte kontroller må ikke samtidig åpne
  detaljer eller utløse dobbelt utført handling. En redigerbar celle beholder
  sin eksplisitte redigeringsfunksjon; tilby en separat detaljhandling.
- I en filvelger eller tydelig merket valgdialog kan dobbeltklikk fortsatt
  bety «velg/åpne». Ikke overstyr etablert adferd uten å skille valg fra
  lesing av detaljer. Batchoppdagelsens valg av info.xml må kontrolleres
  særskilt.
- Dobbeltklikk, Enter og «Detaljer» skal aldri bety Start, Fortsett, Kjør på
  nytt, Stopp, Slett, Flytt, Kopier dokumentfiler, Lagre vurdering,
  Godkjenn, Publiser eller Eksporter. Slike handlinger krever eksplisitt
  kommando og eksisterende sikkerhets-/bekreftelsesmekanismer.
- Dobbeltklikk åpner først DWM-innsyn eller en sikker, eksisterende
  detaljvisning. «Åpne kildefil», «Åpne dokument» og «Åpne mappe» er
  tydelig merkede alternativer. Eksisterende eksplisitte filåpnere kan
  beholdes for faktiske filrader med verifisert sti. Ikke kjør eller åpne
  ukjent aktivt dokumentinnhold automatisk fra en ordinær resultat-/objektrad.
- Source forblir skrivebeskyttet. Ikke endre tekniske råresultater, original
  depotrapport eller faglige beslutninger for å navigere. Bruk eksisterende
  verifiserte Work-indekser; eventuell ny eller reparert avledet indeks
  må følge gjeldende kilde-, ressurs- og Work-kontrakt. Ingen skjult
  kontrollkjøring for å gjøre en detalj tilgjengelig.

## 2. Prioritet 1 – jobb, arbeidsflyt og kjøringer

Skille tre nivåer som i dagens grensesnitt ofte fremstår som «kjøreliste»:

1. **Jobb** – et uttrekk med egen jobb-UID, Source, Work, plan og status.
2. **Planlagt deljobb** – en operasjon i arbeidsflyten (f.eks. A140, A170,
   A210–A260), uansett om den er kjørt.
3. **Faktisk kjøring** – en konkret utførelse med kjørings-ID, operasjon,
   tidspunkt, utfall og eventuell logg/resultat. Samme deljobb kan ha flere
   historiske utførelser; en ekstra deljobb er ikke en ny hovedjobb.

```text
Jobb / uttrekk
  -> Jobbdetaljer (gjeldende plan, Source/Work, status)
      -> Kjøredetaljer
          -> Deljobbdetaljer (forutsetninger og alle faktiske kjøringer)
              -> Kjøringsdetaljer (nøyaktig historisk utførelse)
                  -> Logg
                  -> Resultater og evidens
                  -> Eventuell feil / forklaring / avhengighet
      -> Analyse / Resultatvisninger / Kvalitetssikring
```

### 2.1 Innhold i detaljvisning

**Jobbdetaljer:** jobbnavn, synlig jobb-ID, varig UID som identitetsgrunnlag,
Source/Work, Noark-versjon og usikkerhet, valgt profil, status, siste
kjøring, planlagte/fullførte deljobber, manglende etterkontroll, tekniske
feil. Korte innganger: Kjøredetaljer, Analyse, Resultatvisninger,
Kvalitetssikring, Åpne Work (der tilgjengelig). Enkel og Avansert skal gi
tilgang til samme jobbgrunnlag. Ikke automatisk bytt aktiv jobb i et annet
åpent detaljvindu.

**Deljobbdetaljer:** deljobb-ID, navn, type, beskrivelse, aktuell plan,
forutsetninger/avhengigheter, status, teknisk utfall, start/slutt/varighet
der lagret, liste over alle relevante faktiske utførelser, kildegrunnlag,
tilgjengelige resultater og eventuell begrunnelse for blokkering eller
gjenbruk. En deljobb som aldri har kjørt viser nettopp dette, ikke en
tilfeldig historisk logg fra en annen operasjon.

**Kjøringsdetaljer:** jobb og eksakt kjørings-/operasjonsidentitet,
historisk eller aktiv, lokal tid for visning og bevart original
tidsangivelse, teknisk status, melding/feil, resultater, logg og relevante
manifest-/evidensreferanser. Vis aktiv kjøring med gjeldende tilgjengelige
hendelser uten å bytte en åpen historisk logg til den aktive. Vis
gjenstående etterkontroll separat fra historisk fullføring.

| Kort handling | Mål |
| --- | --- |
| Vis logg | Eksakt valgt kjøring; marker valgt deljobb dersom loggen omfatter hele arbeidsflyten. |
| Vis resultater | Eksakte registrerte resultatlenker for denne utførelsen; vis liste når flere. |
| Vis evidens | Kilde, manifest, rapport-/resultat-ID, omfang og integritet der dokumentert. |
| Vis deljobb | Operasjonsplan og avhengigheter, ikke omkjøring. |
| Åpne Work | Verifisert arbeidsmappe for den aktuelle jobben. |
| Kopier referanse | Brukbar jobb-/kjørings-/operasjonsreferanse, uten automatisk å publisere lokale stier. |

En felles detaljvisning med faner «Oversikt», «Logg», «Resultater» er et
forslag. Gjenbruk eksisterende Kjøredetaljer, logger, resultatlenker og
detaljkomponenter fremfor å opprette parallelle logg-/resultatregistre.
Eksisterende direkte knapp for logg og resultater skal fortsatt være
tilgjengelig. For et enkelt faktisk kjøringsresultat kan direkte
resultatåpning fortsatt være en eksplisitt snarvei.

### 2.2 Kodeverifisert utgangspunkt

- `gui_qt/main_window.py` (`_job_double_clicked`): eksisterende
  dobbeltklikk velger jobben og åpner jobbsiden; jobbens kontekstmeny finnes.
  Behold jobbsiden som naturlig detaljmål, men gjør alle relevante
  handlinger synlige der og likt tilgjengelige i begge modi.
- Samme modul (`_a9_workflow_context_menu`, `_a11_open_selected_workflow_results`):
  Arbeidsflyt har konteksthandlinger for forutsetninger, historikk, resultater
  og Work; en generell radaktivering er ikke påvist i dette oppsettet.
  `_a9_show_selected_subjob_history` filtrerer i dag separate
  `subjob`-kjøringer, ikke nødvendigvis alle hovedarbeidsflytutførelser.
- `run_history_tree.itemDoubleClicked` er koblet til
  `_a11_show_selected_results`. `gui_qt/detached_log_window_v018_a9.py`
  har tilsvarende dobbeltklikk for resultater. Logg er egen handling.
  `_a11_open_history_results` viderefører `run_id` og `operation_id` til
  `operation_result_links`. Dette er viktig eksisterende identitetsbinding.
  Hvis bare planraden brukes, må valg av historisk utførelse gjøres synlig.
- `gui_qt/basic_main_v0111_a1.py` (`_open_basic_run_details`,
  `_basic_add_run_plan`, `_basic_sync_run_plan`): Enkel bruker det samme
  Work-baserte Kjøreløp-vinduet med en separat planliste. Planlisten i denne
  grunnimplementasjonen viser nummer, navn og status. Ved utvidelse må
  faktisk operasjonsidentitet følge raden (ikke avledes fra synlig nummer).
  Kontroller effekt av senere status-/layoutdekoratorer.
- `gui_qt/aftercare_overview_v027_a26.py`: valg av rad oppdaterer
  etterkontrolldetaljer. `aftercare_status_v027_a36.py` viderefører
  statusprojeksjonen. Dobbeltklikk må være lesing av riktig plan/kjøring,
  ikke klargjøring eller start av etterkontroll.
- `gui_qt/active_log_v027_a18.py`, `run_status_v027_a23.py`,
  `run_time_display_v027_a38.py` og `overview_status_v027_a43.py` er
  relevante for aktiv logg, status, historisk tid og Oversikt. Bevar a44s
  sperre mot utilsiktet omkjøring av fullførte jobber.

Dette er kontroll av relevante signalkoblinger og metoder i repoet,
ikke en praktisk verifikasjon av hele sammensatte Qt-vinduet.

## 3. Kart over relevante arbeidsflater

**Les status riktig:** «Påvist» betyr at en konkret kobling eller
detaljhandling ble funnet i gjennomgått a44-kode. «Delvis» betyr at
detaljpanel/handling finnes, men felles aktiveringsmønster eller det ønskede
innholdet ikke er påvist. «Kartlegg» betyr at raden er et relevant
implementasjons-/testpunkt; faktisk oppførsel må kontrolleres før endring.
Ingen av disse betyr at ny funksjon er levert. Inventaret dekker
hovedarbeidsflatene og vesentlige underdialoger, ikke en garanti om at
samtlige 120 Qt-moduler eller hver kontroll er praktisk testet.

Prioritet H: sentral, hyppig brukt eller nødvendig for sporbarhet.
M: relevant utfylling. L: situasjonsavhengig støtte. Full metadata- og
forekomstdekning følger den faglige planen a46–a50, ikke kun GUI-arbeidet.

### 3.1 Jobber og operativ kontroll

| ID | Rad / element | Status i a44 | Ønsket primærhandling og relevante alternativer | Pri |
| --- | --- | --- | --- | --- |
| NAV-01 | Enkel: valgt jobb / jobbvelger / Oversikt | Delvis; jobbvelger og delkort | Åpne Jobbdetaljer for valgt jobb; direkte Analyse, Resultatvisninger, KS, Kjøredetaljer. På en combo er valg fortsatt valg; ikke legg dobbeltklikk på selve comboboxen. | H |
| NAV-02 | Avansert: jobbliste / kjøreoversikt | Påvist; dobbeltklikk åpner jobb, kontekstmeny | Samme Jobbdetaljer; direkte logg, resultat og aktuell plan, ikke start. | H |
| NAV-03 | Avansert: Arbeidsflyt / deljobb | Delvis; kontekstmeny | Deljobbdetaljer med avhengigheter, status, alle kjøringer; velg logg/resultat eksplisitt. | H |
| NAV-04 | Enkel: Kjøredetaljer / Alle deljobber | Delvis; planliste | Samme Deljobbdetaljer som NAV-03. Riktig ID også ved tilleggsdeljobb. | H |
| NAV-05 | Kjøreløp/Kjørehistorikk, festet og eget vindu | Påvist; dobbeltklikk åpner resultat | Kjøringsdetaljer for eksakt utførelse, med Logg og Resultater som tydelige valg. Bevar resultat-snarvei. | H |
| NAV-06 | Kjørelogg / kjøringsvalg / feilhendelse | Delvis; loggvalg finnes | Vis eksakt hendelse og relatert deljobb/resultat. Lesbar tekstlogg skal fortsatt kunne merkes/kopieres; ikke påtving klikk på hver tekstlinje. | H |
| NAV-07 | Kjørefremdrift, statuskort og blokkering | Kartlegg kort/visninger | Åpne aktuell jobb/deljobb eller statusforklaring; tydelig aktiv/historisk, ventende/avbrutt/feilet og gjenstående operasjoner. | M |
| NAV-08 | Etterkontroll / tilleggsdeljobber / reparasjon | Delvis; etterkontrollens radvalg viser detaljer | Vis manglende/gyldig evidens, avhengighet og planlagt gjenbruk/kjøring; egne knapper for klargjør/start. | H |
| NAV-09 | Batchoppdagelse / kandidat til jobb | Påvist; dobbeltklikk brukes til info.xml-valg | Vis Source, kandidatfunn, info.xml, Work-forslag og konflikter. Bevar bevisst valg i valgdialog; egen Detaljer-handling. | M |
| NAV-10 | Resultater / filer i Work, logg-/rapportliste | Påvist; dobbeltklikk i filtreet | Vis filtype, eksakt Work-sti, kjøringskobling, størrelse/hash der kjent; trygg eksplisitt filåpning. Mapper navigerer i treet. | H |

### 3.2 Analyse – aggregater, verdier og objektinnsyn

| ID | Rad / element | Status i a44 | Ønsket primærhandling og relevante alternativer | Pri |
| --- | --- | --- | --- | --- |
| NAV-11 | Analyse / Alle delresultater, Struktur | Delvis; radvalg viser evidens, dobbeltklikk på arkivdel avgrenser | Åpne kontroll-/resultatdetalj eller direkte relevant undergruppe. Fra et totalantall gå til riktig omfang; bevar eksisterende arkivdelavgrensning. | H |
| NAV-12 | Arkiv / arkivdel / strukturmåltall | Delvis; oversikt, objektindeks | Vis valgte arkivdels profil, U2 og underliggende objekter, med native ID. Ikke bruk tittel som unik nøkkel. | H |
| NAV-13 | Perioder og år / diagram / årsrad | Påvist; år i Alle delresultater går til årsfelt | Årsrad/diagramkategori gir dokumentert tidsserie og forekomster der kildeindeks støtter det; vis hvilken datoegenskap som telles, grunnlag og periodevurdering. | H |
| NAV-14 | Metadata og verdier / kontroll / M-ID | Delvis; detaljpanel, standardtekstoppslag, samlingsvalg | Vis Noark-versjon, metadata-/kravreferanse, observerte/forventede verdier, leveringsregler, fordeling og faktisk grunnlag. | H |
| NAV-15 | Observert verdigruppe / avvik / fravær | Delvis; lagrede avviksforekomster | Åpne alle eksakte forekomster i valgte gruppe/omfang; naviger til XML-objekt og vurderingshistorikk. Full generisk populasjon (også vanlige verdier) følger faglig plan; vis manglende grunnlag eksplisitt. | H |
| NAV-16 | Bevaring og skjerming / sammensatte egenskaper | Kartlegg | Vis objekter med skjerming/gradering/kassasjon/sletting og tilhørende metadata, kontekst og evidens; ikke endre skjermingsstatus i Source. | H |
| NAV-17 | Dokumenter og filformater / totalsummer | Delvis; PUID og Dokumentavstemming | Åpne dokumentkjede, inventar, avstemte og uavklarte filreferanser, tydelig enhet. | H |
| NAV-18 | Noark 5-nivåvelger 1–9 og egenskaper | Delvis; direkte objektbro, PUID-visning | Åpne samme nivå og valgte avgrensning med relevante felt/verdigrupper og forekomster; se detaljene per egenskap. | H |
| NAV-19 | Arkivstruktur / hierarkisk objektliste | Påvist; dobbeltklikk går til underobjekter | Bevar hierarkisk neddrilling; vis metadata og relasjoner for valgt objekt. På bladnode åpnes objektets detaljer, ikke et tomt undernivå. | H |
| NAV-20 | Objektets metadatafelt, underobjekt og referanse | Delvis; objektinformasjon og filmappe | Vis feltets verdi, M-ID/kilde når dokumentert, hele sammensatte metadataobjektet, referansemål og relasjoner. Vis XML-kontekst via verifisert kilde. | H |
| NAV-21 | XML-forekomst / linje / kryssreferanse | Delvis; eksisterende XML-innsyn i ulike dialoger | Vis kildefil, XPath, linje (lagret/verifisert), system-ID, forelder/søsken og kilderevisjon; naviger til mål hvis entydig. | H |
| NAV-22 | PUID-gruppe / filtypevelger | Påvist; PUID-tabell dobbeltklikk åpner filer | Bevar PUID → eksakt filutvalg. Venstre filter velger/avgrenser, ikke kopierer. Vis formatvurderingsprofil og faglig status i detaljene. | H |
| NAV-23 | Dokumentfil / PUID-filsider | Delvis; valg viser detaljer | Åpne fildetalj med relativ sti, størrelse, identifisering, manifest og relevante XML-referanser. Åpne dokument/mappe eller vurder fil via egne handlinger. | H |
| NAV-24 | Dokumentavstemming / gjentatte eller uavklarte koblinger | Delvis; egne knapper for to detaljlister | Åpne riktig populasjon for valgt måltall: gjentatt referanse, manglende/ureferert fil, ikke-entydig arkivdel; vis hvorfor kobling er usikker. | H |
| NAV-25 | Kopihistorikk / eksportmanifest | Kartlegg | Vis konkret kopihendelse, utvalg, mål, filantall, integritet og manifest; ikke kopier på nytt. | M |
| NAV-26 | Samlingsvurdering / utvalgte forekomster | Delvis; utvalgs- og redigeringsdialog | Vis valgt verdigruppe/medlem, presist omfang, dokumentert populasjon og eksisterende vurderinger. Avkryssing er utvalg, ikke detaljåpning. | H |
| NAV-27 | Boble / Faglig status / registreringshistorikk | Delvis; a4-boble, A33 statuspanel | Klikk boble eller åpne historikk: tekst, statusfamilie, omfang, direkte/relatert, DAKM-proveniens, aktør/tid; ny vurdering via eget valg. | H |
| NAV-28 | Standardtekster / Kunnskapskatalog / referansesøk | Delvis; valg viser forhåndsvisning | Vis nøyaktig referanse-ID (PUID/M-ID), Noark-versjon, godkjent tekst, målform, revisjon, kilde og anbefalt tiltak; innsetting krever eget valg. | M |
| NAV-29 | Sammenlign uttrekk / tabeller og jobbutvalg | Delvis; sidevis sammenligning | Åpne den konkrete jobbens/arkivdelens relevante Analyse, Faglig status, PUID eller metadata; ikke åpne en annen jobbs aktive rapport. Sammenligningsrad med flere jobber krever eksplisitt valg. | H |

#### Nivå 1–9: detaljmål per objekt

| Nivå | Foreldrerad åpner | Detaljer / alternative innganger |
| --- | --- | --- |
| 1 Arkiv | Arkivdeler og underliggende arkivstruktur | Arkivskapere, status, periode, medium, egenskaper, vurderinger |
| 2 Arkivdel | Klassifikasjonssystemer, klasser, mapper eller registreringer i faktisk struktur | U2-profil, alle relevante fordelinger, perioder, skjerming/kassasjon, faglig status |
| 3 Klassifikasjonssystem | Klasser | Type, ID, struktur, metadata, vurderinger |
| 4 Klasse | Underklasser, mapper og/eller registreringer slik de faktisk forekommer | Klasse-ID, tittel, tomme klasser, referanser, metadata og kontekst |
| 5 Mappe / Sak | Undermapper, registreringer | Type, saksstatus, datoer, parter, skjerming, kryssreferanser, merknader |
| 6 Registrering / Journalpost | Dokumentbeskrivelser og eventuelle direkte dokumentobjekter etter aktuell versjon/struktur | Journalposttype, status, korrespondansepart, avskrivning, dokumentflyt, referanser og skjerming |
| 7 Dokumentbeskrivelse | Dokumentobjekter | Dokumenttype/status, hoveddokument/vedlegg, medium, nummer, parter, vurderinger |
| 8 Dokumentobjekt | Verifisert filreferanse og koblet fysisk dokumentfil der tilgjengelig | Variant, versjon, XML-format, konvertering, sjekksum, størrelse, referanse |
| 9 Dokumentfil / Filformat | Fildetalj (blad), referanser tilbake til alle dokumentobjekter | PUID, MIME, identifiseringsgrunnlag, fysisk fil, formatvurdering, faglig historikk |

Nivå 9 er fysisk fil/format, ikke et nytt XML-hierarkinivå. Relasjoner er
ikke alltid 1:1; mapper/klasser kan være hierarkiske, dokumentobjekter kan
dele filreferanser, og eldre versjoner har ulike tillatte plasseringer.
Følg faktisk struktur og aktuell kildeversjon. U1/U2 og ni nivåer skal
knyttes til de eksisterende individuelle analysene og kanoniske dataene.
Ikke konstruer en normativ kontroll eller forekomst fra en aggregert verdi.

### 3.3 Resultatvisninger – alternativt perspektiv, kilder og evidens

| ID | Rad / element | Status i a44 | Ønsket primærhandling og relevante alternativer | Pri |
| --- | --- | --- | --- | --- |
| NAV-30 | Oversikt / Arkivdeler / Årsfordeling | Delvis; utvalgsdetalj og filåpningshandler | Åpne faglig relevant oversikt/arkivdel/årsprofil; vis kilde og ev. inngang til Analyse med samme omfang. | H |
| NAV-31 | Tekniske kontroller / DWM-test | Delvis; radens detaljer og kildefil | Vis test-ID, status, antall, scope, kjøring, definisjon, funnliste og evidens. | H |
| NAV-32 | Arkade 5 / Arkade-dekning | Delvis; resultat- og dekningsvisninger | Åpne konkret test og forekomst, originalrapport og dokumentert mapping; ikke slå sammen ulike testutfall. | H |
| NAV-33 | PRONOM / Siegfried | Delvis; Siegfried-valg viser detalj | Åpne identifiseringskilde, gruppe, filforekomster og aktiv formatprofil; skille Arkade PRONOM fra selvstendig Siegfried. | H |
| NAV-34 | KDRS Query Standard/U1/U2 / import | Delvis; kilde- og evidensvalg | Vis faktisk rapport, testdefinisjon, import-ID/hash, omfang og relevante tall. Ingen falsk arkivdelkobling fra U2-indeks/tittel. | H |
| NAV-35 | XPath-kontroller / Standardverdier | Delvis; valg oppdaterer detaljer, XML-knapp | Åpne XPath, forventet og observert verdi, status, forekomster, lagret test-JSON og XSD/versjon. | H |
| NAV-36 | Metadata og krav / Verdier og menings-ID / Kravmatrise og XSD / kravreview | Delvis; mange egne tabeller/detaljvalg | Åpne eksakt M-ID, kravkandidat, kildeutgave, avvik, versjonsreferanse og relevante implementerte kontroller; ikke påstå godkjent normativ dekning. | M |
| NAV-37 | Depotrapporter / Evidensfiler / Kildeoversikt | Påvist; klassisk filåpning fra rad med sti | Vis kildedetalj og trygg åpning av akkurat valgt rapport/evidensfil, med rolle, hash, revisjon og relaterte kjøringer. | H |
| NAV-38 | Periodevurdering / Depotvurdering | Påvist; Depotvurdering dobbeltklikk åpner vurderingsdialog | Vis gjeldende og historiske faglige vurderinger og grunnlag. Behold eksplisitt vurderings-/lagringshandling; et dobbeltklikk må ikke lagre. | H |
| NAV-39 | Depotkontroll | Delvis; radvalg viser kontrollgrunnlag | Åpne valgt uttrekks prosess-/evidensdetaljer, Kvalitetssikring, Depotvurdering eller tekniske kontroller. | H |
| NAV-40 | Kanoniske resultatdata / kilder / dekningsmatrise | Kartlegg | Vis kilde-ID, original og avledet resultat, proveniens, manglende evidens og koblinger. Indeksering/ny analyse er egne handlinger. | M |

### 3.4 Kvalitetssikring, faglig status, rapporter og bevaring

| ID | Rad / element | Status i a44 | Ønsket primærhandling og relevante alternativer | Pri |
| --- | --- | --- | --- | --- |
| NAV-41 | Funn og vurderinger / eldre Funnvurdering | Påvist i nyere KS-inspektør; eldre har radvalg | Vis funndetalj, kontekst, XML/evidens, status og faghistorikk; begge bruker felles relevante registre. Ingen automatisk vurdering. | H |
| NAV-42 | Alle tester / veiledet KS / testforekomst | Påvist; test-/forekomstaktivering finnes i inspektør/veiledet KS | Vis kontroll og eksakte funn med sidetelling, «Neste/Forrige», XML-kontekst, metadata og kilde. | H |
| NAV-43 | Arkivdeler i KS | Delvis; arkivdelvisning og merknad | Åpne samme arkivdels profil, funn og egne depot-/periodevurderinger, skille ufordelte funn. | H |
| NAV-44 | Kilder og evidens i KS | Påvist; kildefilrad åpnes | Vis rapport-/kildegrunnlag og verifisert åpning; bruk hash og rapportbinding. | H |
| NAV-45 | Faglig status / sammendrag og registreringer | Påvist; radvalg oppdaterer status/registreringsdetaljer | Åpne eksakt statusomfang og historikk, direkte/relaterte vurderinger, ikke dobbeltell samlinger. | H |
| NAV-46 | Sjekkliste / METS / DIAS-metadata | Delvis; radvalg viser detalj | Vis kontrollpunkt, evidens, metadata/kilde, tidligere og gjeldende vurdering, historisk/importert kontra Work. Redigering/lagring er eget valg. | H |
| NAV-47 | Rapportutkast / faglig rapportutvalg / mottakere | Delvis; utvalg og detaljpanel | Vis fullstendig tekst, vurderingskilde, innhold/omfang og valgt mottaker; forhåndsvisning, generering og eksport må være egne handlinger. | H |
| NAV-48 | Rapport / samlerapport / genererte rapportpakker | Delvis; jobbutvalg og åpning av eksport | Åpne valgt rapport eller manifest, jobb-/rapportrevisjon, format og vedlegg. Vis hvilken pakke som er intern; ingen automatisk utsendelse. | H |
| NAV-49 | Bevaring / AIC/AIP-kandidat / DIAS-kobling | Kartlegg | Vis pakkekandidat, manifest, kuratert evidens, PREMIS, kontrollstatus og beslutningsgrunnlag; ingen pakking/finalisering på dobbeltklikk. | M |

### 3.5 Innstillinger og støtte

Disse er ikke faglige vurderingsflater, men samme tydelige navigasjon er
ønsket der de representerer underliggende konfigurasjon eller diagnostikk.

| ID | Rad / element | Status i a44 | Ønsket primærhandling og relevante alternativer | Pri |
| --- | --- | --- | --- | --- |
| NAV-50 | Innstillinger: eksterne verktøy / verktøyhelse | Kartlegg | Vis valgt verktøys versjon, sti, status, kontrollgrunnlag og feilmelding; ny verktøytest eksplisitt. | M |
| NAV-51 | Innstillinger: kontrollprofil, deljobbrekkefølge, depot-/formatprofil | Kartlegg | Vis profilens operasjoner, avhengigheter, gjeldende regler og kilde/revisjon; separat rediger/lagre. | M |
| NAV-52 | Innstillinger: DAKM-pakke / oppslag | Delvis; status og kontrollknapp | Vis pakkeversjon, målform, dekning, referanser og begrensninger; eksplisitt last inn på nytt. | M |
| NAV-53 | Lagringssted / Source-Work-kobling / mottakskandidat | Kartlegg | Vis rolle, sti, identitet, tilgang og konflikt; ikke endre kobling ved dobbeltklikk. | M |
| NAV-54 | Konsollvarsel / feilmelding / teknisk diagnostikk | Kartlegg | Vis konkret relevant hendelse og logg, med kopierbar tekst og trygg filtrering. | L |

## 4. Felles kontekst og detaljkontrakt

Målet er et felles logisk handlingslag, ikke nødvendigvis én stor dialog.
Bruk eksisterende Workbench-API-er og kildebundne lese- og visningstjenester.
En detaljhandler bør få en eksplisitt, verifiserbar målreferanse fra
raddata (f.eks. `Qt.ItemDataRole.UserRole`), ikke bare gjeldende aktiv jobb
og radnummer. Følgende er konseptuelle felt, ikke nye avtalte JSON-felt.

| Mål | Identitetsgrunnlag som må bevares |
| --- | --- |
| Jobb | Varig `job_uid`, lokal jobb-ID som visning, verifisert Work-/Source-binding |
| Planlagt deljobb | Jobbidentitet + stabil `operation_id`, faktisk plan og avhengighet |
| Historisk/aktiv kjøring | Jobbidentitet + `run_id` + `operation_id`; eksakt hendelsesreferanse der nødvendig og tilgjengelig. Hvis flere utførelser fortsatt er tvetydige, vis valg/ukjent. |
| Kontrollresultat | Kilde, kontroll-/test-ID, omfang, rapport-/kjøringsrevisjon og evidensreferanse |
| Arkivdel / Noark-objekt | Kilde-/indeksrevisjon, strukturell identitet og entydig native system-ID der finnes; behold etablerte objektordninger og begrensninger |
| Metadata-/verdigruppe | Noark-versjon, kontroll-/metadata-ID, eierobjekttype, feltsti, eksakt råverdi, omfang og populasjonsrevisjon |
| Dokumentfil / PUID | Verifisert dokumentomfang, inventar-/Siegfried-kjøring, relativ filsti og referanser, identifikasjonsgrunnlag |
| Vurdering/samling | Jobb- og rapporthash, funn-/mål-/samlingsidentitet, hendelses-ID/revisjon, medlemsgrunnlag der tilgjengelig |
| DAKM-standardtekst | Referanse-ID, aktuell versjon, pakke-/vurderings-/oversettelsesrevisjon og målform |
| Rapport/pakke | Eksakt Work/eksport, rapportrevisjon og manifest; mottakerrolle |

Felles regler:

- Detaljvinduets tittel viser type + jobb og relevant omfang, f.eks.
  «Kjøringsdetaljer – EKSEMPEL-JOBB – A170», «Metadata – Journalstatus – Arkivdel 2»,
  eller «Dokumentfil – fmt/18». Vis eksakt identitet i detaljfelt, og ikke
  gjett Noark-versjon, PUID eller arkivdel når ukjent.
- Valgt kontekst skal følge åpningen fra oversikt til detalj og videre
  gjennom relasjoner. Hvis flere kilder/versjoner er aktuelle, la brukeren
  velge; ikke ta nyeste basert på filtid, første treff eller tidligere jobb.
- Når en liste sorteres, filtreres, oppdateres eller pagineres, skal
  handlingen fortsatt treffe objektet bak den valgte raden. Høyreklikk
  på en annen rad må bruke den raden. Under innlasting eller hvis mål
  er blitt utdatert, sperr handling eller vis en presis forklaring.
- Ved flere åpne jobber/arbeidsflater må et detaljvindu enten beholde sin
  opprinnelige kontekst eller tydelig indikere et eksplisitt jobbbytte.
  Automatisk oppdatering av aktiv kjøring må ikke overstyre historisk valg.
- Mangler logg, resultater, full forekomstliste eller kildeverifisering,
  vis «Ikke tilgjengelig» med årsak, ikke tomt vindu, 0 eller en fremmed
  kilde. Historisk, delvis, avbrutt og ukjent grunnlag skilles fra null.
- Behold Source/Work-sikkerhet: revalider sti, jobb-/rapportbinding og
  symlink/reparse-point-regler ved åpning. Gjenbruk eksisterende
  kontrollert filåpning. Avvis utrygg eller endret kilde, ikke fall tilbake
  til å lete etter likt filnavn i andre jobber.
- Store XML-/JSONL-/SQLite-grunnlag skal leses sidevis/strømmende,
  med avbrytbar bakgrunnsinnlasting og tydelig fremdrift. Ingen ny
  fullskanning på hvert radvalg. Begrensede treff må merkes som utvalg,
  ikke fullstendig populasjon.
- Lukk/tilbake skal ikke utilsiktet miste ulagrede fagtekster. Ved
  eksplisitt redigering beholdes etablerte lagre-/forkast-/avbryt-valg.
  Ved endring i grunnlag må gamle vurderinger ikke stille overføres.
- Bobleindikator og faglig status følger punkt 6.4–6.5 i
  [faglig hoveddokument](../quality/NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md).
  En merknad eller arvet/relatert vurdering er ikke automatisk aksept av
  alle underobjekter. Detaljvisningen viser faktisk omfang og historikk.

## 5. Gjennomføring og akseptanse

Dette er én tverrgående GUI-/innsynsoppgave, ikke en bestilling om
å implementere 54 uavhengige nye dialoger. Start med eksisterende
funksjoner, gjør handlingene konsistente og gjenbruk komponentene.
Utvid resten sammen med faglig plan. Versjonsplassering utover første
prioritet avtales senere.

| Trinn | Omfang | Ferdig når |
| --- | --- | --- |
| D1 – operativ navigasjon (første prioritet, foreslått sammen med a45) | NAV-01–10, særlig jobb, planlagt deljobb og faktisk kjøring | Samme detaljer/eksakt logg/resultat fra begge modi og festet/eget vindu. Ingen omkjøring. |
| D2 – eksisterende Analyse og Resultatvisninger | NAV-11–29, 30–40 | Gjenbruk detalj-/objekt-/fildialoger, tydelige primærhandlinger, alternativ kildeåpning og tilbakeflyt. Manglende metadata-/forekomstgrunnlag registreres som faglige gap, ikke falske detaljer. |
| D3 – faglig vurdering og rapport | NAV-27, 38, 41–49 | Boble, faglig status, registreringshistorikk, funn, vurderingsgrunnlag og rapportvalg deler kontekst. Samme registre og eksisterende mottaker-/revisjonskontroller beholdes. |
| D4 – utvidet innhold | Nivå 1–9, metadata/verdifordeling, forekomster og standard/krav | Integreres med a46–a50 og reell kilde-/populasjonsdekning. Ingen ny parallell analysemotor. |
| D5 – støtte og ergonomi | NAV-50–54 og løpende GUI-ToDo | Konsekvente navn, synlige handlinger, tastatur, kontekstmeny og praktisk retest. |

### 5.1 Praktiske tester før et punkt kan lukkes

For hvert NAV-punkt som implementeres, noter versjon/commit og både
automatisert og praktisk kontroll. Test på Windows med `start.bat` og
`test.bat` iht. repo-reglene. En dokumentasjonsregistrering lukker ikke
punktet. Test de samme handlingene i Enkel og Avansert der de finnes.

- [ ] **Tre jobber, ulike tilstander:** åpne først og tredje jobb fra
  liste/oversikt. Jobbdetaljer, Source, Work, logg og resultat stemmer med
  valgt jobb. Test også en ikke-kjørt jobb, ferdig jobb, avbrutt jobb og
  historisk ferdig jobb med gjenstående etterkontroll. Ikke start en
  teknisk kjøring bare for å demonstrere navigasjon.
- [ ] **Flere kjøringer av samme deljobb:** velg to forskjellige historiske
  rader for eksempelvis A140 eller A170 i en egnet eksisterende Work-jobb
  (eller testfixture). Dobbeltklikk/Enter, Logg og Resultater åpner rett
  `run_id` og `operation_id` – også fra festet og eget vindu. Logg som
  omfatter hele hovedkjøring er tydelig merket.
- [ ] **Ingen kjøring/ingen evidens:** planlagt deljobb uten logg,
  historisk kjøring uten resultatindeks, manglende fil, tvetydig
  arkivdelkobling og utilgjengelig Work. Vis begrensning, ikke fallback.
- [ ] **Valg og identitet:** sorter kolonne, filtrer, bytt side, oppdater,
  åpne fra høyreklikk på en ikke-aktiv rad. Bruk rett element, ikke
  indeks i usortert liste. Bevar valgt historisk kjøring ved liveoppdatering.
- [ ] **Analyse:** fra total → arkivdel → egenskap → verdigruppe →
  forekomster → objekt/XML → fil. Test et vanlig metadatafelt, et avvik,
  avskrivningsmåte og en PUID-gruppe med flere filer. Skill null fra
  ufullstendig grunnlag. Test 3.1, 4.0 og 5.0 når versjonsgrunnlag er relevant.
- [ ] **Hierarki:** dobbeltklikk på klasse med underklasse, mappe med
  undermappe, registrering med dokumentbeskrivelse, dokumentobjekt med
  gjentatt filreferanse og bladnode uten barn. Ikke vis tomt undernivå
  som eneste resultat. Bevar objektets faktiske plassering/identitet.
- [ ] **Faglig historikk:** åpne direkte boble og relatert boble i begge
  perspektiver og KS; kontroller tekst, omfang, antall, DAKM-revisjon og
  bruker/tid. Ulagret redigering håndteres eksplisitt. Ingen ny vurdering
  oppstår ved visning eller dobbeltklikk.
- [ ] **Rapport/manifest:** åpne eksakt rapportrevisjon og valgt
  mottakergrunnlag, inkludert historisk rapport; ikke generer, skriv
  over eller send rapport ved navigasjon.
- [ ] **Kontroller uten konflikt:** avkryssing, stopp, sortering,
  ekspanderingspil, redigerbar celle, Enter i søk og filvelger beholder
  riktig funksjon. Dobbeltklikk gir én handling; ingen utilsiktet
  mutasjon i Source/Work, jobbliste, kjøring eller fagstatus.
- [ ] **Tastatur, lesbarhet og store data:** samme åpning via knapp og
  Enter; logisk fokus/tilbakeflyt; norsk navn, tilstrekkelig plass på
  laptop og stor skjerm, responsiv innlasting og avbryt. Test store
  indekser og behold begrensninger/sidevisning.

### 5.2 Automatiserte regresjonskrav

Test mål-/identitetsbinding og ruting uavhengig av Qt der mulig.
Legg native Qt-tester til faktiske aktive visninger og relevante
historiske kombinasjoner. Verifiser at dobbeltklikk/Enter/knapp bruker
samme read-only handlingsrute, at avkryssing ikke trigges to ganger,
at en valgt historisk rad holder rett identitet etter oppdatering, og
at `start`/`continue`/`save`/`export`/`copy`-API-er ikke kalles ved
detaljåpning. Gjenbruk eksisterende testsikkerhet og milepælassertions;
ikke senk tidligere krav eller endre gamle resultater for å få grønn
test.

## 6. Kodekart og kontroll av faktisk a44-status

Gjennomgått kildegrunnlag er den eksakte a44-commiten. Tabellen nedenfor
er inngang til videre implementasjon, ikke et pålegg om å endre alle
filene. Enkelte basisklasser utvides av senere dekoratorer og
startoppkobling. Verifiser aktiv klasse/signal før endring; en funksjon
i en historisk fil er ikke i seg selv bevis på at den kalles i siste
GUI. Ingen fullstendig kjørbar Qt-regresjon er utført i denne
dokumentasjonsøkten.

| Område | Relevante moduler i `gui_qt/` |
| --- | --- |
| Aktiv oppkobling / felles shell | `__main__.py`, `main_window.py`, `basic_main_v0111_a1.py`, `basic_main_v0113_a2.py`, `basic_multijob_v022_a1_2.py`, `production_home_v020_a2.py` |
| Kjørehistorikk og logg | `detached_log_window_v018_a9.py`, `run_details_layout_v024_a4.py`, `active_log_v027_a18.py`, `run_status_v027_a23.py`, `run_time_display_v027_a38.py`, `basic_run_compact_v027_a15.py` |
| Etterkontroll og batch | `additional_subjobs_v027_a14.py`, `repair_v027_a24.py`, `aftercare_overview_v027_a26.py`, `aftercare_status_v027_a36.py`, `batch_discovery_v027_a11.py` |
| Analyse | `analysis_workspace_v027_a2.py`, `analysis_workspace_v027_a3.py`, `analysis_workspace_v027_a4.py`, `workshop_v027_a37.py` |
| Objekt- og filinnsyn | `noark_object_browser_v027_a5.py`, `noark5_document_workbench_v027_a6.py`, `noark5_format_overview_v027_a7.py`, `noark5_format_overview_v027_a8.py`, `noark5_format_overview_v027_a9.py` |
| Samling, kunnskap og faglig status | `collection_workspace_v027_a31.py`, `knowledge_v027_a27.py`, `knowledge_v027_a28.py`, `professional_status_v027_a33.py`, `multijob_analysis_v027_a34.py` |
| Resultatvisninger | `result_center_v018_a13.py`, `result_center_v019_a1.py`, `result_center_v0110_a4.py`, `result_center_siegfried_v0111_a3.py`, `result_navigation_v020_a6.py`, `depot_process_v027_a1.py` |
| Kilde og standard | `noark5_xpath_audit_v021_a1.py`, `standard_values_v0114_a2.py`, `canonical_results_v0115_a3.py` |
| Vurdering, KS | `qa_review_v021_a13.py`, `qa_workflow_v022_a3.py`, `depot_review_v019_a2.py`, `ks_workshop_v022_a12.py`, `ks_inspector_v023_a1.py`, `ks_metadata_v023_a2.py`, `ks_value_inspection_v023_a3.py`, `ks_guided_v023_a4.py`, `ks_paged_v023_a12.py` |
| Rapport og bevaring | `professional_workshop_v027_a32.py`, `checklist_v021_a15.py`, `dias_metadata_v021_a16.py`, `report_selected_v018_a12.py`, `reporting_preservation_v020_a4.py` |
| Konfigurasjon | `setup_tool_health_v024_a5.py`, `setup_run_profiles_v022_a9.py`, `profile_editor_v022_a9.py`, `workflow_order_v022_a6.py` |

Relaterte kontrakter og dokumenter:

- [Arbeidsflyt, jobber og batch](../JOBS-AND-BATCHES.md)
- [Arbeidsflate og kjørelogger](../APP-WORKSPACE-AND-RUN-LOGS.md)
- [Etterkontroll og evidensavhengigheter](../workflow/ETTERKONTROLL-OG-EVIDENSAVHENGIGHETER.md)
- [Analyse, innsyn og dataarkitektur](../architecture/ANALYSE-INNSYN-OG-DATAARKITEKTUR-VEIVALG.md)
- [Noark 5-objektnavigasjon](../quality/NOARK5-OBJEKTNAVIGASJON.md)
- [Kontrollnivåer og filformater](../quality/NOARK5-KONTROLLNIVAER-OG-FILFORMATER.md)
- [Resultatvisning og depotprosess – kodekart](../quality/RESULTATVISNING-AVVIK-OG-DEPOTPROSESS-KODEKART.md)
- [Noark-kildepolicy](../NOARK-SOURCE-LIBRARY.md)
- [Faglig kontroll og rapportering](../quality/NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md)

Ved a54-gjennomgang registreres per NAV-ID: aktiv rute i gjeldende kode,
implementert/delvis/åpent, relevant automatisert test, praktisk verifikasjon
og resterende begrensning. Bruk syntetiske fixtures og generiske beskrivelser
av praktiske funn; måledata og uttrekkseksempler kan publiseres når de er vurdert som ikke-sensitive; identifiserende arkivinnhold beholdes lokalt.

Oppdater NAV-status etter faktisk implementasjon og test. Nye funn føres
med neste NAV-ID eller som et konkret GUI-ToDo-punkt som viser tilbake
hit. Hovedmålet er sikker, kontekstriktig neddrilling med minst mulig
unødvendig navigasjon, ikke et krav om å gjøre alle GUI-elementer
dobbeltklikkbare.

## A54: gjennomgang av dokumenterte NAV-krav

Alle de 54 eksisterende kravradene beholdes. Gjennomgangen nedenfor gjelder
kravgrunnlaget og endringene i a54, ikke verifisering av alle aktive Qt-signaler
eller praktisk akseptanse. Ingen NAV-krav lukkes på denne bakgrunnen.

| NAV-gruppe | Endring / fortsatt arbeid |
| --- | --- |
| 01–08 | Felles indeksstatus-/etterarbeidsdialog, valgfrie profiloperasjoner. Full runner-, logg-, Kjøredetaljer- og hovedstatusparitet gjenstår. |
| 09–18 | Eksisterende jobboppdagelse, filvisning, analyse og nivåinnganger beholdt. Retest og øvrig detaljparitet gjenstår. |
| 19–21 | Felles søkefane og egen Arkivstruktur-fane, eksakt hierarkinavigasjon, XML-kildefil/linje. Sikkert koblet rot-XML-kontekst og felles omfangsfiltre er åpne. |
| 22–24 | Eksakte dokumentreferanser og verifisert åpning fra treff, valg ved flere referanser. Full PUID-/avstemmingsparitet må testes. |
| 25–29 | Historikk, samlingsvurderinger, DAKM og sammenligning beholdes; ingen ny implementasjon av disse NAV-kravene. |
| 30–40 | Klassiske Resultatvisninger og kontroll-/evidensdetaljer beholdes. Full integrasjonsgjennomgang åpen. |
| 41–49 | KS, rapportering og bevaring beholdes. Ingen ny godkjennings- eller distribusjonsfunksjon; full praktisk gjennomgang åpen. |
| 50–54 | Ressursgrenser i Setup, valgfrie A270/A280 i profil og Kilde og integritet i Innsyn. Øvrige verktøy-/lagrings-/logg- og geometriinnganger må verifiseres. |

Praktisk a54-test skal inkludere Enter i søk, flere kilder, manglende og
stoppet indeks, valg av treffgruppe, flertydig dokumentreferanse, direkte
åpning, tilbake til tidligere søketreff, splitterlagring og kontroll av at
Source og historiske Work-resultater ikke blir endret. Oppdater status per
NAV-ID først etter faktisk verifisering av aktiv GUI-rute.

## a56 – gjennomgang per NAV-ID

Baseline: `dev-0.2.7-alpha`, `dda672ddd225a48b87ec02c5b3c73f279bec7508`
(a55). Den pushede testoppsummeringen viser 5617 kjørt, 5567 bestått,
50 hoppet over, ingen feil. Dette er ikke akseptanse per krav.
Gjennomgangen følger `gui_qt/__main__.py`, installasjonskjeden og
relevante kodeutdrag i den låste revisjonen; de gjennomgåtte lokale
erstatningsfilene er kontrollert med Git-blobhash. Hele repository og
native Qt var ikke tilgjengelig under a56-gjennomgangen.

Status: **D** = delvis kodebelegg for kravet (ikke full paritet),
**K** = relevant komponent kartlagt, ende-til-ende-rute eller vesentlig
kravdel fortsatt ikke bekreftet, **R** = konkret rettelse i dette
inkrementet, praktisk akseptanse fortsatt åpen. Ingen krav lukkes her.
Modulnavn viser til `gui_qt/` med mindre annet fremgår av konteksten;
indeks-/avhengighetsmodellene ligger i `app/`. Testreferanser er relevante
eksisterende `tests/test_<navn>.py` (uten prefiks/suffiks), ikke en
påstand om utført enkeltvis test. Sjekk faktisk aktiv rute og dokumenter
praktisk kontroll etter punkt 5.1 før lukking.

<!-- audit-matrix-start -->
| NAV-ID | Status | Kodebelegg / rute eller komponent | Relevant regresjon | Resterende akseptanse |
| --- | --- | --- | --- | --- |
| NAV-01 | D | navigation_v027_a45: opening_step, job_details, workspace_grid; index_projection_v027_a55.install | v027_a45_navigation, v027_a55_index_integration | Retest alle jobbtilstander, bytte av jobb og de fire inngangene i Enkel. |
| NAV-02 | D | navigation_v027_a45: _job_double_clicked, row_key, job_details | v027_a45_navigation | Retest sortert/filtrert rad og kontekstmeny; rett Source/Work og ingen kjøring. |
| NAV-03 | D | navigation_v027_a45.install_navigation_v45 + detail_integration_v027_a48.install_run_navigation | v027_a45_navigation, v027_a48_detail_viewer | Plan, null/én/flere kjøringer, tilleggsdeljobb og stoppkolonne; full avhengighetsvisning åpen. |
| NAV-04 | K | run_status_v027_a23.refresh_plan og felles a45/a48-detaljrute | v027_a23_live_status, v027_a45_navigation | Koble/retest samme detaljer fra alle Enkel-planrader og tillegg, ikke bare hovedtreet. |
| NAV-05 | D | navigation_v027_a45.wire_detached/run_details; detail_integration_v027_a48.install_run_navigation | v027_a45_navigation, v018_a11_operation_history | Festet/eget vindu, eksakt run_id og operation_id etter oppdatering; resultat-/loggparitet. |
| NAV-06 | D | active_log_v027_a18.open_history_log, refresh_operation_history | v027_a18_gui_log, v027_a23_log_navigation | Retest historisk logg vs aktiv, feilhendelse og eksakt relatert deljobb. |
| NAV-07 | D | run_status_v027_a23.refresh_plan/refresh; index_projection_v027_a55.refresh | v027_a23_live_status, v027_a25_run_status_cards, v027_a55_index_integration | Aktiv hovedjobb og etterarbeid adskilt; live avbrudd/fortsettelse og sperrebegrunnelse. |
| NAV-08 | D | index_batch_v027_a54.IndexBatchDialog.inspect/start_jobs/pause; a55 index_execution | v027_a26_aftercare_overview, v027_a55_index_integration | Verifiser A140/A210–260 og A270/A280 uten ny hovedjobb; status og gjenbruk. |
| NAV-09 | D | batch_discovery_v027_a11.BatchDiscoveryDialog._select_info_xml, _render_candidates | v027_a11_batch_discovery | Retest kandidatens detalj, konflikt og Work-forslag; dobbeltklikk skal ikke registrere ukontrollert jobb. |
| NAV-10 | D | detail_integration_v027_a48._a11_open_operation_results/ install_classic | v027_a48_detail_viewer, v027_a48_detail_gui | Eksakt Work-referanse, historiske bytes, mapper, store filer og tilbakeflyt. |
| NAV-11 | K | analysis_workspace_v027_a4.AnalysisWorkspaceDialogV4._selection; individual_analysis_v027_a46.show_detail | v027_a46_individual_analysis | Retest total → delresultat → riktig arkivdel/objekt; ingen falsk populasjon. |
| NAV-12 | D | workshop_v027_a37.ObjectBrowserV37._refresh_page; portable_insight_v027_a52.AccessDialog._load | v027_a37_navigation, v027_a52_portable_insight | Native-ID og flere like titler; arkivdelsprofil, U2 og kontekst i begge perspektiver. |
| NAV-13 | K | individual_analysis_v027_a46.show_detail; result_center_v019_a1.refresh | v027_a46_individual_analysis, v019_a2_depot_review | Årsrad/diagram til datoegenskap og forekomster; faktisk rute og tilbakeflyt må verifiseres. |
| NAV-14 | D | metadata_distribution_v027_a47.MetadataDialog._load_fields/_load_groups; metadata_reference_v027_a49.CatalogueDialog | v027_a47_metadata_distribution, v027_a49_metadata_reference | Retest alle tre Noark-versjoner og ukjent/flertydig M-ID. |
| NAV-15 | D | metadata_distribution_v027_a47._open_occurrences/_open_missing, OccurrencesDialog._open_xml | v027_a47_metadata_distribution, v027_a50_observed_assessments | Retest vanlige verdier, fravær, repeterte felt og historikk; behold valgt omfang. |
| NAV-16 | K | metadata_distribution_v027_a47.MetadataDialog, individual_analysis_v027_a46 | v027_a47_metadata_distribution, v027_a46_individual_analysis | Sammensatt skjerming/gradering/kassasjon/sletting og verifisert objektgrunnlag er ikke fullstendig kartlagt. |
| NAV-17 | D | noark5_document_workbench_v027_a6._refresh_groups/_show_details; workshop_v027_a37._open_reconciliation | v027_a6_document_workbench, v027_a37_navigation | Inventar vs referanser vs dokumentfiler; klikk fra alle totalsummer og rett populasjon. |
| NAV-18 | D | individual_analysis_v027_a46.install_individual_analysis_v46, open_metadata/open_individual/_open_controls | v027_a46_individual_analysis, v027_a47_metadata_distribution | Nivå 1–9, valgt arkivdel og egenskap; full PUID-/metadata-paritet åpen. |
| NAV-19 | D | portable_insight_v027_a52.AccessDialog._load/_back; workshop_v027_a37.ObjectBrowserV37 | v027_a37_navigation, v027_a52_portable_gui | Retest bladnode/undernivå, valgt side og tilbake til fellessøk; ingen tom detalj som eneste resultat. |
| NAV-20 | D | portable_insight_v027_a52.AccessDialog._selected; detail_integration_v027_a48.install_objects | v027_a52_portable_insight, v027_a48_detail_viewer | Sammensatte felt, M-ID, referansemål, relasjoner og verifisert XML-kontekst. |
| NAV-21 | D | metadata_distribution_v027_a47.OccurrencesDialog._open_xml; detail_integration_v027_a48.install_objects | v027_a47_metadata_gui, v027_a48_detail_viewer | Retest faktisk fil/linje, XPath, versjon, rot-XML og kryssreferanse uten gjetting. |
| NAV-22 | D | noark5_format_overview_v027_a9._show_groups/_open_compact_details; a6._selected_formats | v027_a7_format_overview, v027_a9_format_policy_compact | Sorter/filter/velg PUID, åpne eksakt filutvalg og aktiv faglig profil. |
| NAV-23 | D | noark5_document_workbench_v027_a6._selected_file_changed/_show_details; insight_search_v027_a54.SearchPanel.select | v027_a6_document_workbench, v027_a54_insight_indices | Relativ fil, identifisering, hash og flere XML-koblinger; dokumentåpning og retur. |
| NAV-24 | D | workshop_v027_a37.UnlinkedFileDialog/_open_reconciliation; insight_search_v027_a54.object_id | v027_a37_navigation, v027_a54_insight_indices | Retest gjentatt/manglende/ureferert og ikke-entydig arkivdel; dokumenter med flere referanser. |
| NAV-25 | K | noark5_document_workbench_v027_a6._copy_selected; portable_insight_v027_a52.CopyDialog | v027_a6_document_workbench, v027_a52_portable_insight | Egen historikk for konkret tidligere kopihendelse/manifest ikke verifisert; ingen ny kopi ved navigasjon. |
| NAV-26 | D | collection_workspace_v027_a31.CollectionDialog._selected_count; observed_assessments_v027_a50.open_group | v027_a31_collections, v027_a50_observed_assessments | Medlemmer, eksakt omfang, avkryssing og direkte/relaterte registreringer. |
| NAV-27 | D | professional_status_v027_a33.ProfessionalStatusDialog; observed_assessments_v027_a50.ReviewDialog | v027_a33_professional_status, v027_a50_observed_assessments | Boble og tekst i alle relevante perspektiver; historikk/DAKM og ingen automatisk arv. |
| NAV-28 | D | knowledge_v027_a28.KnowledgeCatalogueDialog/ReuseDialog/_select_knowledge | v027_a28_knowledge, v027_a49_metadata_reference | Retest PUID/M-ID, versjon, målform og revisjon; separat eksplisitt innsetting. |
| NAV-29 | D | multijob_analysis_v027_a34.MultiJobAnalysisDialog._selection_changed/_choose_report | v027_a34_multijob_analysis | Fra sammenligningsrad til konkret valgt jobb/arkivdel; tvetydig rad krever valg. |
| NAV-30 | K | result_center_v0110_a4.ResultCenterWindow.refresh; result_center_v019_a1.refresh | v019_a2_qt_wiring, v019_a2_depot_review | Retest oversikt → arkivdel/år → Analyse med rett omfang; endelig signalparitet åpen. |
| NAV-31 | D | ks_workshop_v022_a12._refresh_tests_table; ks_inspector_v023_a1._test_double_clicked/_show_inspector | v022_a12_ks_workshop, v023_a1_arkade_inspector | Teknisk test-ID, definisjon, omfang og eksakt kjøring/funn/evidens fra klassisk visning. |
| NAV-32 | D | result_center_v019_a1._filter_coverage; ks_inspector_v023_a1.OccurrenceInspectDialog | v019_a2_qt_wiring, v023_a1_arkade_inspector | Original Arkade-rapport, mapping og konkrete forekomster; separate testutfall. |
| NAV-33 | K | result_center_siegfried_v0111_a3.ResultCenterWindow.refresh; a6/a9 dokument- og PUID-visning | v027_a7_format_overview, v027_a38_siegfried_and_run_time | Skille Arkade PRONOM og Siegfried, åpne rett kilde og gruppe i Resultatvisninger. |
| NAV-34 | D | result_center_v019_a1._filter_kdrs; individual_analysis_v027_a46.show_detail | v027_a46_individual_analysis, v019_a2_qt_wiring | Retest Standard/U1/U2 import-ID, hash, rapport og avgrensning; ikke koble arkivdel på tittel. |
| NAV-35 | D | noark5_xpath_audit_v021_a1.XPathCoverageDialog._selection_changed/_open_result | v021_a1_xpath_audit, v027_a49_metadata_reference | Fra kontroll til forventet/observert, forekomst, XSD og valgt versjon; gammel/ny rute. |
| NAV-36 | D | noark5_xpath_audit_v021_a1._render_metadata/_render_a8/_render_a9/_render_a10; a49 CatalogueDialog | v021_a1_xpath_audit, v027_a49_metadata_reference | Kravkandidat, kildereferanse, versjon og implementerte kontroller uten normativ dekningspåstand. |
| NAV-37 | D | detail_integration_v027_a48.install_classic/_open_file_path | v027_a48_detail_viewer, v027_a48_detail_gui | Kilde-, rapport- og revisjonsbinding, historisk resultatfil og sikkert filvalg. |
| NAV-38 | R | depot_review_v019_a2.DepotReviewPanel.current_row/_apply_filter/_period_selected; a56 sperre | v019_a2_depot_review, v027_a56_depot_review_filter | Retest hele uttrekket/arkivdel, filter og gammel/ny rapport; ingen lagring ved visning. |
| NAV-39 | D | depot_process_v027_a1._show_selected/_open_guided_ks/_open_depot_review/_open_technical | v027_a32_professional_reporting, v019_a2_depot_review | Retest riktig uttrekks prosessgrunnlag og status etter navigasjon. |
| NAV-40 | D | canonical_results_v0115_a3.CanonicalResultsDialog._selection_changed/select_matrix_profile | v0115_a1_canonical_results | Kilde-ID, original/avledet, proveniens, manglende evidens og kobling til relevant visning. |
| NAV-41 | D | ks_inspector_v023_a1.KsWorkshopDialog._show_inspector; qa_workflow_v022_a3.QaFindingReviewDialogV022A3 | v023_a1_arkade_inspector, v023_a4_guided_review | Sammenlign eldre funnvurdering og ny KS på felles register/eksakt funn, ikke automatisk lagring. |
| NAV-42 | D | ks_inspector_v023_a1.OccurrenceInspectDialog._selected/_open_evidence; ks_paged_v023_a12 | v023_a1_arkade_inspector, v023_a12_paged_review | Paging, Neste/Forrige og XML/metadata/kilde for eksakt testforekomst. |
| NAV-43 | K | ks_workshop_v022_a12._refresh_parts_table; depot_review_v019_a2._period_selected | v022_a12_ks_workshop, v019_a2_depot_review | Riktig arkivdel, ufordelte funn og overgang til egen depot-/periodevurdering. |
| NAV-44 | D | ks_workshop_v022_a12._open_selected_source/_open_relative; detail_integration_v027_a48.install_ks | v022_a12_ks_workshop, v027_a48_detail_viewer | Evidens-/rapporthash, rett fil, ingen fallback ved manglende kilde. |
| NAV-45 | D | professional_status_v027_a33.ProfessionalStatusDialog/KsWorkshopDialogV33; a50 ReviewDialog | v027_a33_professional_status, v027_a50_observed_assessments | Direkte/relatert, DAKM og tell samlinger riktig; fullt felles tverrperspektiv åpent. |
| NAV-46 | D | checklist_v021_a15.DepotChecklistDialog._select/_open_complete_metadata; dias_metadata_v021_a16._selected | v021_a15_depot_checklist, v021_a16_complete_dias_metadata | Sjekkpunkt, bevis, metadata og eksplisitt lagring; full tastatur-/detaljparitet. |
| NAV-47 | D | report_workflow_v027_a51.install; ks_paged_v023_a12._export | v027_a51_observed_reporting, v027_a32_professional_reporting | Eksakt mottaker/revisjon og lesbar forhåndsvisning; ingen distribusjon fra navigasjon. |
| NAV-48 | D | report_selected_v018_a12.SelectedReportDialog._selected_ids/_open_latest | a16_selected_report, v027_a51_observed_reporting | Velg historisk pakke og konkret jobb, hash/manifest og samlerapport; ingen ny eksport ved åpning. |
| NAV-49 | K | reporting_preservation_v020_a4.refresh; canonical_results_v0115_a3; a55 indekskvitteringer | v0115_a15_preservation, v027_a55_index_integration | Endelig AIP/AIC-kandidat, innsynsindeksers bevaringsutvalg og DIAS-kobling ikke ferdig verifisert. |
| NAV-50 | D | setup_tool_health_v024_a5.install_tool_health_setup; index_policy_v027_a54 | v024_a5_tool_health, v027_a54_insight_indices | Verktøyhelse, faktisk programversjon/stier, ressursgrenser og sperreårsak etter omstart. |
| NAV-51 | D | profile_editor_v022_a9; workflow_dependencies_v022_a7; format_assessment_layout_v026_a2 | v022_a6_workflow_order, v027_a14_profile_sync, v027_a55_index_integration | Egendefinert A270/A280, rekkefølge og standardprofiler, depot-/formatprofil og lagring. |
| NAV-52 | D | knowledge_v027_a28._load_dakm/KnowledgeCatalogueDialog; setup a27/a28 | v027_a27_knowledge, v027_a28_knowledge | DAKM-pakkevalg, status, eksakt kildeversjon og eksplisitt oppdatering. |
| NAV-53 | K | batch_discovery_v027_a11._choose_work_folders; navigation_v027_a45.identity; a55 index_status.identity | v019_a4_storage_portability, v027_a11_batch_discovery | Frakoblet/relokalisert Work, rett identitet, konflikt, Source-rolle og trygg mottakskandidat. |
| NAV-54 | K | active_log_v027_a18.install_active_run_log; gui_qt/__main__._boot_phase | v027_a18_gui_log, v022_a12_1_console_dpi | Diagnostikk/varsler og logg for faktisk feil; DPI/Qt-avvik og synlig fallback må testes. |
<!-- audit-matrix-end -->

## a57 – konkret navigasjonskonsolidering

Utgangspunkt: pushet a56 `35b600fe4c6ba3c3c2dca35fda26591a1e2156ac`.
Ingen nye operative handlinger eller faglige vurderingsregler innføres.

- NAV-01–06: behold de fire hovedinngangene, eksisterende Start/Fortsett og
  Funnvurdering. Detaljer-knapper i Avansert bruker samme eksisterende
  identitetsbundne ruter som radaktivering. Historikkens nye kontekstmeny
  kontrollerer fortsatt jobbidentitet og aktuell rad før logg/resultat.
- NAV-03–06 / NAV-37: resultatvalg er skrivebeskyttet; Enter og dobbeltklikk
  følger valgt, synlig rad. En historisk kjøring knyttes til konkret run-ID
  og deljobb. Sammendrag av teknisk utfall kommer før identitetsfeltene;
  teknisk fullføring betyr ikke faglig godkjenning.
- NAV-11 / NAV-14–18 / NAV-28–29: eksisterende Analyse-innganger grupperes
  i et kompakt rutenett, med beholdte handlinger, tilgjengelighet og omfang.
- NAV-38: dobbeltklikk/Enter åpner lesbart vurderingsgrunnlag, ikke
  beslutningsdialogen. Eksplisitt vurderingshandling og a56s filter- og
  identitetsvern beholdes. Panelorientering kan endres uten å bygge nye rader.
- NAV-54: separat lokal modusgeometri og avgrenset gjenoppretting av
  hovedvinduet; eksisterende popup-policy beholdes.

Full paritet for kontekstmenyer, alle arbeidsflater, native flerskjerm/DPI,
undervinduer og praktisk ende-til-ende-navigasjon står fortsatt åpen. Bruk
NAV-matrisen over og GUI-ToDo for akseptanse; ingen hele punkter lukkes her.



## a61 – aktiv jobb og merkede jobber i Avansert

NAV-01–08 og NAV-51: aktiv jobb er fortsatt enkeltrad for detaljnavigasjon,
arbeidsflyt og de fire hovedinngangene. Egen lokal merking styrer bare
forhåndsvalg i felles kjøreplanlegger, aldri Start/Fortsett, detaljnavigasjon
eller faglig vurdering. Ved filter vises antall skjulte merkede jobber;
merkede identiteter kontrolleres på nytt før åpning. Markering i merkekolonnen
eller Space på aktiv rad utløser ikke jobbaktivering eller kjøring.

Aktiv jobb har direkte inngang til a59s ressursundersøkelse og eksisterende
indeksetterarbeid. Plan, sist undersøkte anslag og sist kontrollert
indeksstatus er forskjellige fakta. En avbrutt dokumentfase presenteres
ikke som ferdig eller null ressursbehov. Den ordinære sikkerhetskontrollen
ved indeksstart beholdes. Praktisk verifisering av merking, riktig omfang,
alle fire resultatruter og tilbakeflyt gjenstår.


## A20 – filinnsyn og indeksdekning

Fra indeksstatus velg Dokumentdekning og markerte rader, avkryssede
A280-jobber eller hele jobblisten. Eksporter hele valgte jobbutvalget eller åpne en jobb for statusfilter,
verifisert dokumentåpning, forsøkshistorikk og CSV av hele filteret.
Selektiv klargjøring for nytt forsøk finnes i ordinær dokumentindeks'
dekningsvindu. Marker en eller flere egnede statusrader, bekreft, lukk
dekningsvinduet og velg Fortsett. Etter en oppfriskning er tidligere
fortsatt verifiserbare indekserte filer uendret. Se indeksarkitekturen.

Felles søk har valgt arkivdel og objektnivå, separat treffgruppe per
kilde og åpning av fysisk fil fra dokumenttreff også uten entydig
objektkobling når A280-hash finnes. Vis i arkivstruktur og XML-linje
beholder eksisterende navigasjon. Åpne logg, manifest og støttet rapport
fra kontekstlogg, kopihistorikk og resultatvalg i intern filviser.
Eksplisitt ekstern programåpning gjelder lokal kopi. Ukjente typer
viser egenskaper eller sperre. Full NAV-paritet, intern Office-visning og
samlings-/A50-historikk står åpne. Test høy DPI, låst tempkopi, endrede
filer, storfil og samtlige innganger på Windows før sluttakseptanse.
