# Repo-arbeidsregler: Data Workflow Manager (DWM)

### DIAS-pakkeplan og bevaringslogg (v0.3.3)

- Samme eksplisitt valgte inventar i pakketre og pakkemotor. Ny pakke
  arver ikke kontrolljobb. Fra jobb velges arkivversjon/rapporter eksplisitt;
  ingen mutasjon av Source, Work eller aktiv jobb. Lagring av lokal plan
  er ikke godkjenning eller fixity-attest. Ikke skjul endrede kilder.
- Skill EPP SIP/AIC før ingest fra AIP-0 i depot. Behold streng egen
  produksjonsprofil, rapporter avvik i ekstern referansekontroll separat.
  Ingen automatisk retting av ekstern PREMIS eller LOB-referanser.
- Behold loggenes historie og IDs. Teknisk detalj og varig depotlogg
  i TXT/JSON(L) er projeksjoner; ingen automatisk pakking av flerjobblogg.
  Pakkens endelige kvittering utenfor forseglet TAR; faktisk ingest
  krever eget belegg. Se docs/LOGGING-PROVENANCE.md.
- Import av oppsett med de tre hovedmappene skal bevare rekursiv
  struktur uten ekstra hovedmappenivå. Eksplisitt flervalg er atomisk;
  ikke pakk en ferdig AIC/IP-TAR inn som nytt arkivinnhold. Tidligere
  reserverte genererte filer utelates kun etter uttrykkelig valg.
- DWM-historikkforslag er eksplisitt kilde-/omfangsvalg, ikke
  proveniensgenerering; bevar originale bytes/ID-er og rapportert vs.
  faktisk utført. SIARD-rolle i planen er manuell og ikke attest.


### Uavhengige arbeidsflater og kildebundet kontekstanalyse (v0.3.2-a35)

- Steg 5 og 6 skal fungere samtidig på ulike skjermer, også under
  merknadsredigering. Steg 6 er separat, beholder eksakt jobb og
  rapportrevisjon; én aktiv gjennomgang per hovedvindu. Dialoger
  blokkerer bare sin faktiske eierkjede. Gjenbruk read-only periode-/
  objekt-/XML-innsyn uten å endre aktiv gjennomgang.
- XML-innsyn gjenbruker attestert A48-projeksjon, paginert søk og
  eksakte nodeidentiteter (også minifisert XML), versjonert A49
  feltsti for M-ID, original alltid skrivebeskyttet. Ikke utled
  historisk kravdekning fra XSD-søk.
- Kontekstanalyse bruker eksakt KS-post/objekt-ID/Source-attest og
  registrerte felt på riktig eier. Ingen gjetning om roller, leder,
  skyld eller sammenheng fra oppsummeringsfunn. Skill kildepost og
  unike objekter; manglende og multiple verdier synlig. Personnavn
  skal ikke automatisk inngå i forslag.
- Felles merknad til eksplisitt delgruppe bruker eksisterende KS
  forhåndsvisning, writer-lock, historikk og rapportvalg.
  Uvurderte direkte poster bare; ingen implisitt Arkade-sammendrag
  eller overskriving. Store populasjoner/puljer avgrenses synlig.

### Kontekstbasert navigasjon og stabil arbeidsflate (v0.3.2-a34)

- Hovedtall i steg 6 skal lede til den eksisterende objekt-/filvisningen
  for eksakt valgt jobb, nivå og arkivdel. Bruk kildeverifisert identitet,
  eventuelt eierlinje og system-ID; ukjent eller flertydig kobling skal
  ikke skjules. Tilbake beholder opprinnelig filter, område og rad.
- Standardverdiinnsyn grupperes på M-ID, men referanseversjon, test-ID,
  lagrede verdier og antall bevares hver for seg. Vis registrert
  referanseliste som gjeldende katalog, ikke som lagret testgrunnlag,
  dersom den mangler i rapporten. Ikke summer versjonsgjentakelser.
  Eksakt katalog-/XSD-feltsti er navigasjonsforslag, ikke historisk
  dekning. Vis objekter, forekomster og XML særskilt.
- Bruk eksisterende verifisert dokumentkopi ved dokumentinnsyn;
  ikke endre Source eller start ny kontroll ved radaktivering.
- Reserver én stabil, avkortet linje for aktuell fil under indeksering,
  tom når ingen fil vises. Tilpass native Qt-geometri til ferdig
  layoutminimum og skjerm; steg 6 har fast topp og bunn.

### Redaksjonell tekstkorreksjon uten ny vurdering (v0.3.2-a33)

- Skill eksplisitt mellom «Rediger merknad»/«Lagre tekstkorreksjon» og
  «Revurder faglig». Redaksjonell retting endrer bare KS-merknad eller
  depotets ingress/hovedtekst; behold vurderings-ID, status, opprinnelig
  ansvarlig, tidspunkt, rapportvalg og formell beslutning.
- Originale vurderingshendelser/historikk skal forbli uendret. Én
  atomisk, sporbar tekstkorreksjonsregistrering per handling, også når
  merknaden gjelder mange funn. Logg redaktør, tidspunkt og før/etter.
  Gjeldende tekst projiseres fra eksakt vurderings-ID; ny faglig
  vurdering erstatter gjeldende tekst, aldri den eldre korreksjonsloggen.
- Sperr endret kildegrunnlag, tekstversjon, vurdering og medlemskap.
  Gruppemerknad rettes samlet, ikke som skjult revurdering av enkeltfunn.
  Tekstkorreksjon skal ugyldiggjøre eldre rapportforhåndsvisning;
  opprinnelig vurderingsdato/ansvarlig og rapportvalg beholdes.
  Tidligere tekst i intern korreksjonslogg er ikke rapportinnhold.

### Kildebundet funninnsyn og frikoblet depotkladd (v0.3.2-a32)

- Depoteditor fra trinn 5/7 er ett selvstendig vindu per jobb, rapportavtrykk
  og eksakt omfang. Eiermodal navigasjon skal ikke låse denne editoren.
  Lagre kun mot uendret grunnlag og gjeldende beslutning; ingen automatisk
  lagring eller flytting av kladd ved bytte av omfang.
- Revisjon av samlet KS-merknad bruker eksakt lagret gruppe-ID og gjeldende
  medlemmer; behold historikk og individuelt revurderte funn. Sperr endret
  grunnlag eller medlemskap; ingen implisitt vurdering av nye medlemmer.
- Radaktivering åpner kildepost(er) og eksisterende detaljvisninger.
  Oppsummeringsfunn skal vise dokumenterte underliggende kontroller; skille
  referanseversjoner, forekomster, kildestatus og faglig vurdering.
  Ikke gjett XML-linje, system-ID, M-ID, standardverdi eller PRONOM-kobling.

### Varig hovedvurdering og responsiv arbeidsflate (v0.3.2-a31)

- Hovedvurderingen gjelder eksakt hele uttrekket. Én eksisterende
  historikkført depotvurdering, med separat valgfri ingress og obligatorisk
  hovedtekst (eldre reason). Åpne gjeldende tekst for redigering, lagre
  eksplisitt ny revisjon; aldri kopier vedtak til arkivdel. Ingen automatisk
  omskriving av gammel vurdering, testresultat eller Source.
- Rapportens per-rapport-valg for ingress og hovedtekst (øverst, senere,
  utelatt) skal virke i alle presentasjonsmaler og formater. Utelatt tekst
  fjernes også fra fagregister/CSV/JSONL, ikke bare skjules i hovedrapporten.
  Behold valgt status, vilkår, kildebelegg og komplett teknisk register;
  frys valg og katalogrevisjon. Skille profilens standard-innledning og
  uttrekkets ingress. Endret vurdering krever ny forhåndsvisning.
- Gjeldende hovedvurdering er synlig separat i trinn 7 uansett valgt
  arkivdel. Ingen sikker arkivdeltilordning er ikke et beslutningsomfang.
  Sperret observert vurdering er ikke attestert mot eksakt grunnlag;
  forklar årsak og behold historikk. Kort avviksstatus er ikke godkjenning.
  Mulig motstrid mellom tekst og status må være synlig som varsel;
  ikke endre eller skjul lagret valgt konklusjon automatisk.
- Innholdstilpass kolonner ved fylling, font- og viewportendring, ikke
  lagre automatisk bredde som manuell. Behold eksplisitt manuell justering
  og tilbakestilling; panelene følger tilgjengelig vindusstørrelse.

### Varig arbeidsflatekontrakt (v0.3.2-a30)

- Trinn 6 Faglig gjennomgang skal aldri pakkes inn i en dialogomfattende
  scroll-reserve. Jobb-/omfangsinformasjon, nivåmeny og bunnhandlinger
  ligger utenfor rulleområdet; kun faglig innhold kan rulle.
- Behold eksisterende knapper, handlingsroller, aktivering og
  fokus-/eierregler. Bunnhandlinger brytes over rader etter faktisk
  bredde/skriftstørrelse; samlet vurdering og retur er alltid tilgjengelig
  når de er relevante, også etter maksimering. Ikke fjern scroll-reserven
  for andre dialoger. Test normal åpning, maksimering, resize, begge
  arbeidsveier, store tabeller, forstørret skrift og retur.

### Varig brev- og sluttkontrollkontrakt (v0.3.2-a29)

- Brevfeltene avtale, pakkenummer, journalreferanse og faktisk mottaksdato
  er individuelle rapportparametere, ikke profiltekst. Bare entydig
  importert avtale/pakkenummer kan foreslås fra valgt Work; ikke bruk
  uttrekksdato som mottaksdato eller generisk referanse som journalreferanse.
- Frys valgte brevfelt og avtrykk sammen med rapporten. Behold eksplisitt
  utkaststatus og separat teknisk status og faglig vurdering. Ingen
  godkjenning eller kassasjonsfullmakt fra mal eller standardtekst.
- Sluttkontroll: sammenlign faktisk rapport i alle valgte formater mot
  grunnlag og reelle eksempelbrev; skill dokumentstruktur fra visuell
  kontroll i faktisk leser. Reelle navn, utdrag og testfiler skal ikke
  følge med i delta eller Git. Manglende akseptanse dokumenteres.


### Varig leveransekontekst (v0.3.2-a28)

- Registrer produksjons-/HIST-base, migrering, relaterte uttrekk og
  dokumentversjoner som eksplisitt kildehenvist kontekst i valgt Work.
  Ingen automatisk identitetskobling fra navn, filtype eller systemprofil.
  Kildehenvisning er registrert av utførende, ikke teknisk verifisert.
- Kontekst bindes til Work-UID og depotgrunnlagets SHA-256. Ny revisjon
  krever gjennomgang og eksplisitt lagring på nytt. Ingen endring av
  Source eller andre jobber; ikke slå sammen tellinger eller teststatus.
- Rapportvalg for kontekst gjelder kun den enkelte rapport. Frys eksakt
  registrering, forfatter, tidspunkt og avtrykk; endret lagret kontekst
  sperrer eksport av uaktuell forhåndsvisning. Dynamiske forslag bruker
  kun valgt kontekst; entydig relatert ID eller ukjent, aldri første treff.

### Varig rapportbyggerkontrakt (v0.3.2-a27)

- Samme profilregister og rapportmotor. Eldre profiler uten layout bruker
  standardrekkefølge; gjenbruk eksisterende kapittel-/format-/vedleggsvalg.
  Profilvarianten kan ha ordnet kapittelgrupper, eksakte tekstbindinger og
  presentasjonsmal; bruk per-jobb overstyring uten å endre lagret profil.
- Flytt hele genererte kapitler (inkludert tabeller og ankre), ikke løsrev
  kildeverdier. Identitet, utkast, valgt samlet vurdering, komplett
  funnregister og manifest er obligatorisk; ikke innfør nye kontrollfakta
  for uimplementerte R-moduler. Test faktisk dokumentrekkefølge.
- Tekstbinding er ressurs-ID, revisjon og SHA-256, aldri automatisk siste.
  Manglende/avvikende lokal revisjon sperrer generering inntil import eller
  eksplisitt fjerning/ny binding. Profilutveksling inneholder referanser;
  del ressursfilene separat. Bekreft forslag på nytt per rapport som a26.
- Standard, kort sammendrag og faglig brevutkast er presentasjonsmaler
  av samme rapport, ikke journalføring, signert brev eller nytt vedtak.
  Detaljrapport og valgte vedlegg følger alltid.

### Varig kontrakt for dynamiske rapporttekster (v0.3.2-a26)

- Bruk kun eksplisitt tillatte felt fra effektive rapportparametere,
  bundet Work og rapportidentitet; vis feltkilde og manglende grunnlag.
  En slik parameter er ikke selvstendig verifisert arkivmetadata.
- En deklarativ regel styrer forslag, ikke teknisk status, faglig vurdering
  eller vedtak. Ingen kode, rekursiv utfylling eller implisitt treff ved
  manglende verdi. Bekreft eller utelat hvert forslag eksplisitt.
- Frys eksakt ressursrevisjon, kildeverdier, regelutfall, opprinnelig
  forslag, valgt tekst og avtrykk, bundet til jobb/katalog/rapport-ID/dato.
  Endret grunnlag krever ny bekreftelse. Utelatt forslag skal ikke lagre
  tekst eller feltverdier i rapportpakken. Inkluderte forslag er ikke
  anonymisert; gjør dette synlig før bekreftelse.

### Standardrapporter og tekstressurser (v0.3.2-a25)

- Enkel/Medium/Full skal fortsatt kunne brukes direkte uten å åpne
  LEGO-tilpasning. Valg av presentasjon (f.eks. kort sammendragsforside)
  endrer ikke faglig grunnlag, vedlegg eller registrert beslutning.
- Tekstressurser har stabile ID-er og uforanderlige revisjoner;
  gjenbruk portable profiler og per-bruker datarot. Konflikt avvises;
  frys valgt tekst og revisjonsavtrykk i rapport. Ikke utfyll
  uverifiserte felt eller evaluer tekst som kode. Lokal historikk og
  faglig beslutning holdes separat fra gjenbrukbare standardtekster.

### Varig rapportmålbilde (v0.3.2-a24)

- Behold én innholdsstyrt LEGO-motor og ett kildebundet rapportgrunnlag.
  Nye R-moduler og tekstressurser skal gjenbruke eksisterende
  profiler, fagregistreringer og eksportkjede. Ikke bruk mottaker
  til å velge rapportinnhold; et senere brev kan ha adressering.
- Skill automatisk kildefelt, regelstyrt tekst, faglig bekreftet
  halvautomatisk forslag og manuelt innhold. Frys effektive valg,
  kilde-/ressursrevisjoner og eksplisitt faglig tekst ved eksport.
  Ikke generer vedtak fra teknisk status eller antall avvik.
- Vedlegg A–D og E skal være sporbare til samme faktiske pakke;
  verifiser faktisk PDF/Word-innhold, ikke bare filendelse.

### Varig kontrakt for rapportopprydding (v0.3.2-a23)

- Skill rapportintegritet/publisering fra opprydding av private
  konverterings- og stagingmapper. En verifisert rapport skal ikke
  forkastes ved midlertidig Windows-lås. Behold konverteringsfeil,
  avbrudd og alle eksisterende manifest- og publiseringssperrer.
- Avgrens retry; journalfør kun eksplisitt forlatt, identitetsverifisert
  privat mappe, og retry automatisk også ved neste start. Aldri skann
  rapportmål eller slett andre mapper, Source, Work eller ferdig rapport.
  Test vedvarende WinError 145, faktisk rapportbyte og utsatt retry.

## Gjeldende utviklingsstatus og varig dokumentasjon

- Start med `docs/README.md`, gjeldende øverste plan i
  `docs/TODO-ROADMAP.md` og `docs/CODE-MAP.md`. Bruk konsolidert
  backlog og relevante fag-/arkitekturdokumenter for detaljene.
- Ved arbeid med lagret kontrollgrunnlag, A29, PUID eller etterarbeid:
  les `docs/workflow/ETTERKONTROLL-OG-EVIDENSAVHENGIGHETER.md` og
  EW-punktene i `docs/plans/DWM-BACKLOG-CONSOLIDATED.md` først.
  Kartlegg faktisk aktiv installasjonskjede; gjenbruk eksisterende
  produsent, leser, register og GUI før ny kode.
- Oppdater roadmap, relevant backlog, kodekart og tekniske kontrakter
  når funksjon eller plan endres. Skill planlagt, levert, praktisk
  observert, verifisert og gjenstående akseptanse. Historiske planer
  beholdes, men merkes ved erstatning. Ingen avhengighet av samtalehistorikk.
- Ingen ny test eller automatisk arbeid ved åpning bare fordi DWM har
  ny versjon. Gyldig lagret evidens gjenbrukes; ny godkjent kjøreplan
  kan inkludere nødvendig etterarbeid. Behold kilde-/revisjonsbinding,
  historikk, særskilt faglig status og Source/Work-grensene.

## MÅ gjøres før ny utvikling – gjenbruk først

- Kartlegg eksisterende funksjon, innganger, data-/evidensmodell, GUI,
  registre, versjonerte overstyringer, dokumentasjon og regresjonstester
  før du foreslår eller implementerer ny kode. Søk i repo (CODE-MAP, backlog,
  kildefiler, aktive installasjons-/importkjeder og tester); sjekk også
  eldre versjoner der funksjonen kan allerede være utviklet.
- Gjenbruk den aktive, ferdig utviklede arbeidsflaten og dens funksjoner;
  utvid eller koble den inn fremfor å lage en forenklet parallellvisning.
  Behold funksjonalitet, brukertilpasninger, sikkerhetsgrenser og samme
  persistente register. Ingen dobbeltimplementering uten dokumentert
  teknisk begrunnelse og avklaring med prosjekteier.
- Ved levering: oppgi hva som er gjenbrukt, hva som faktisk er nytt, hvilke
  eksisterende tester som er kjørt og hvilke akseptansepunkter som gjenstår.

## MÅ leses først ved Noark 5-arbeid

1. Les `docs/NOARK-SOURCE-LIBRARY.md` før du tolker eller endrer noe om
   Noark 5 (v3.1, v4.0, v5.0), metadata, krav, XML, XSD, XPath og tester.
2. **IKAMRs autoritative interne Noark 5-referansesamling er
   `IKAMR/digital-archive-workflow/docs/kilder/noark/noark5/`.** Bruk alltid
   dette repoets konkrete dokumenter og XSD-filer først. Registrer versjon,
   filsti og kildecommit ved hver analyse. Ikke forveksle intern kildefasit
   med det offisielle normative opphavet (Riksarkivet/Arkivverket/Nasjonalarkivet).
3. Originale historiske XPath-kilder for KDRS Query Standard/U1/U2 ligger i
   `IKAMR/KDRS_Query/doc/xml-queries_noark5_2026-05-26*.txt`.
   DWM-kopier ligger i `docs/reference/kdrs-query/`. KDRS Query er et
   historisk testgrunnlag, ikke en offisiell Noark-standard.
4. Eksterne offisielle kilder kan brukes til kvalitetskontroll. **Hvis de
   avviker fra vår samling, åpne en dokumentert QA-sak med repositoriets eier før
   noen kildefiler, normative antakelser eller regler endres.** Etter
   godkjent beslutning oppdateres kilderepoet først, deretter DWM.
5. Hold Noark 5 v3.1, 4.0 og 5.0 adskilt; ingen stilletiende ekvivalens.
   Skill mellom XSD-validering, verdilisteavstemming, KDRS-regresjon og
   depotfaglig vurdering. Katalogtreff betyr ikke normativ dekning.
6. Rapporter eksplisitt det som ikke er kontrollert. Ikke kall 15 registrerte
   XSD-filer eller 60 XPath-tester «komplett normativ kravdekning».
7. Respekter Source/Work-grensene, og skriv aldri om depotets originaldata.
   Brukeren håndterer Git commit og push; lever deltaer uten å committe.

## Varig vindus- og rapportregel (a21)

- Alle modale dialogbokser i DWM (inkludert Qt-meldinger,
  bekreftelser, filvelgere og nestede dialoger) åpnes over faktisk
  kallende vindu på samme skjerm; behold brukerens størrelse om den
  passer. Ikke flytt/endre eieren, ikke global always-on-top.
  Ved lukking går fokus tilbake til aktuell eier. Bruk felles
  applikasjonsfilter og korrekt eksplisitt parent. Uavhengige ikke-modale
  arbeids-/ressursvinduer beholder sin egen geometri.
- Utførende og organisasjon kommer fra lokal DWM-brukerprofil;
  arkivskaper, arkiveier og depot fra kildebasert leveransemetadata der
  det finnes. Vis og avklar depotavvik; ikke antag roller. Ingen
  hardkodede personverdier, og ingen ny kildeimport ved rapportåpning.
  Standard rapportforelder er `repository_operations/report` ved siden av
  `dwm`, underlagt eksisterende mål- og integritetssperrer.

## Brukerregistrering og identitet (a22)

- Aktiv desktop-GUI krever komplett lokal DWM-profil (navn, brukernavn,
  e-post, organisasjon og kortnavn) etter datamigrering og før API,
  hovedvindu eller arbeid. Gjenbruk samme editor og register som Setup.
  Avbryt stopper oppstart; eksisterende bruker-ID og historikk beholdes.
- Senere flerbruker/klient-server: gjenbruk transportnøytral identitet
  og IdentityProvider; skill registrering fra autentisering/autorisasjon.
  Frys brukeridentitet per jobb/handling; ikke tilskriv historikk eller
  pågående kjøring til ny aktiv bruker. Ingen parallell frontend/backend-logikk.

## Indeksvinduer og status (a31–a33)

- Lesende indeksstatus skal aldri starte indeksbygging eller endre Source,
  Work-evidens, kjøreplan eller lagret kontrollresultat. Radmarkering er
  ikke avkryssing for kjøring.
- Bevar historisk kjøremarkør og feilhistorikk separat fra verifisert
  artefaktstatus, projeksjonsdekning og ressursanslag. Ukjent grunnlag
  skal ikke vises som verifisert. Faktisk binding og kontrollpunkt
  verifiseres før skriving; autosave/progresjon er ikke kildeendring.
- Utsatte Qt-callbacker skal eies av riktig levende dialog/widget;
  avbryt og avvent arbeidere før sletting. Test gjentatt åpning/lukking
  og lukk under asynkront arbeid med native Qt på Windows. Headless
  tester alene er ikke akseptanse for Qt-livssyklus.

- Lange indeksoperasjoner skal ha eid arbeider, synlig fase, starttid,
  medgått tid, tid siden arbeidersignal og separat målt fremdrift.
  Ikke fabriker prosent, ETA eller heartbeat fra GUI-timeren. Avbrudd
  er forespurt inntil faktisk avslutning; håndter sakte OS-I/O uten
  ubegrenset blokkering på GUI-tråden.
- Historisk status er ikke kryptografisk bevis. Behold ny komplett
  verifisering ved faktisk bruk/kjøring og nødvendige integritetskrav.
  Del kun allowlistede tekniske aggregater, aldri arkivverdier eller
  interne caseopplysninger i repo, tester eller diagnostikkeksport.

- Kvitteringshistorikk leses avgrenset i eksakt Work, ikke ved full
  indeks-/Source-verifisering. Isoler blokkerbar, rent lesende I/O når
  nødvendig; bare en slik leserprosess kan stoppes tvungent. Behold
  operasjonsreservasjon til avslutning er bekreftet, og eksisterende
  kontrollpunkter og verifiseringskrav før indeksstart.

- GUI-handlinger skal gi synlig respons også ved en sperre, mislykket
  import/oppstart eller avbrudd. Ikke skjul feil i stille retur fra en
  aktiv knapp. Korreler tekniske forsøk i eksisterende lokal applogg;
  loggskrivingsfeil skal være synlig. Direkte Applogg skal kunne åpnes
  uten Work-/Source-oppslag eller jobblisteregistrering. Ikke bland
  lokal klientdiagnostikk med arkivresultater/PREMIS.

- Når en Qt-klasse bruker et attributt som også er navnet på en native
  metode, bruk den native klassemetoden eksplisitt eller gi attributtet
  annet navn. Reservasjoner skal ikke bli hengende ved feil under oppsett.
- Fang lokal stack ved exception (uten locals), med korrelasjon og
  avgrensning. Vilkårlige Work-/Source-unntak kan inneholde arkivverdier;
  behold tekniske fakta, ikke slik råtekst. Standard diagnostikkeksport
  rekonstrueres fra faste felt og pseudonymer; rå lokal hendelse krever
  eksplisitt gjennomgang og advarsel. Behold feil hvis loggskriving feiler.

## ⛔ ABSOLUTTE REGLER FOR DELTA-ZIP (SKAL ALLTID FØLGES)

**EN DELTA SKAL VÆRE FERDIG TIL Å PAKKES UT DIREKTE I REPOROTEN.**

1. **IKKE LEGG `README_A<n>.md`, `README.A<n>.md`, `README_A<n>.txt`,
   tilsvarende engangs-README eller annen forklaring inne i delta-ZIP.**
   Dette gjelder uansett versjon og skrivemåte.
2. Delta-ZIP skal ha korrekte relative stier og inneholde **kun nødvendige
   nye eller endrede filer som skal beholdes i repoet**. Ikke pakk inn en
   ekstra toppmappe, dokumentasjonsstøy, genererte filer, `__pycache__`, lokale
   testresultater, tilfeldige audit-artefakter eller midlertidige verktøy.
3. **Lever ferdige fullstendige erstatningsfiler.** Standardprosedyren er å
   pakke ut ZIP med overskriving. **Ikke krev `apply_v...py`, patcher eller
   etterfølgende Python-kommandoer for å aktivere endringene.** Unntak kan
   bare gjøres når direkte filutskifting er teknisk uforsvarlig eller klart
   mer tungvint; forklar årsaken *før* leveransen.
4. Hvis unntaket i punkt 3 brukes, skal det oppgis nøyaktig hvilke engangs-
   skript, hjelpefiler og tilhørende tester som kan slettes etter vellykket
   kjøring. Slike filer skal **aldri** ukritisk følge med til neste commit.
5. Lever eventuelle installasjonsinstruksjoner, endringsliste, teststatus,
   forbehold og oppfølgingspunkter **som egen Markdown-fil i samtalen utenfor
   delta-ZIP**. Informasjonsfilen skal ikke bli en ekstra fil i repoet.
6. En oppdatering av `AGENTS.md` eller annen faktisk repo-regel kan ligge i
   deltaen **kun når den er en tilsiktet varig repoendring**; dette er ikke
   en README for hver delta.
7. Skill mellom **produksjonskode**, **varige regresjonstester** og **engangs-
   installasjonshjelp**. Behold nødvendige produksjonsfiler og reelle tester.
   Slett ikke kode som er i bruk uten å kontrollere import/avhengigheter.
8. Deltaer må bygge på avtalt commit/branch, ha riktig versjonsnummer, bevare
   kollegaers endringer og kontrolleres med fil-/syntakstester så langt mulig.
   Ved usikker lokal kode må behovet for brukerens filer avklares; ikke
   overskriv fremmed kode på antakelser.
9. **Ingen commit, push, merge eller release utføres av AI.** Brukeren utfører
   Git-operasjoner etter kontroll med `test.bat` og praktisk verifisering.

## Varige dokumentasjons- og release-regler fra v0.2.6-a1

1. Bruk `docs/README.md` som teknisk inngang og GitHub Wiki for nybegynnere.
   **Ingen nye løse filer i `docs/`-roten.** Oppdater kanoniske fagfiler i
   relevant undermappe. Historiske alpha-notater er allerede arkivert under
   `docs/history/`; ikke legg nye `V0xx-A*.md` eller andre engangsnotater der.
2. Kjør `py tools/docs_layout.py --check` før hvert alpha-delta. Denne sperren
   inngår i `tests/test_docs_layout.py` og avviser nye rotfiler og aktuelle
   versjonsspesifikke alpha-notater. Eldre kompatibilitetsunntak beholdes.
3. Nye versjonstester skal verifisere **milepæler**, ikke likhet med
   `VERSION == "X.Y.Z-aN"`. Bruk `tests/version_assertions.py` og
   `assert_release_at_least` ved behov. Ikke innfør alpha-låser som må
   repareres ved sluttversjon.
4. Kjør `py tools/release_gate.py --development` under utviklingen, og
   `py tools/release_gate.py` ved ferdig release. Den valgfrie
   `tools/release_prepare.py` klargjør kun versjonsfilene når gjennomgåtte
   releasenotater finnes. Full `test.bat` må bestå på både siste alpha og
   ferdig release. Release-ZIP skal aldri kreve etterfølgende patchscript.

5. **Oppdater varig dokumentasjon ved hver utviklingsleveranse.** Samme
   delta som kodeendringene skal inneholde oppdatert `CHANGELOG.md` og
   relevante kanoniske fag-/arkitekturdokumenter, backlog og ToDo der
   endringene berører dem. Dokumenter funksjonalitet, tekniske beslutninger,
   begrensninger og akseptansekriterier. Skill mellom planlagt, implementert,
   automatisert testet og praktisk verifisert; dokumenter også det som
   gjenstår. Leveransenotater til brukeren erstatter ikke dokumentasjonen
   i repoet.
6. **Hold `CHANGELOG.md` kortfattet.** Bruk korte sammendrag per alpha
   og release; detaljer hører hjemme i kanoniske fag-/arkitekturdokumenter
   eller relevante planer. Ved avsluttet release-serie vurderes arkivering
   av den detaljerte alpha-historikken samlet under `docs/history/`, med
   et samlet releasesammendrag og lenke til arkivet i `CHANGELOG.md`.
   Bevar sporbarhet og historiske testutfall. Ikke opprett separate
   engangsnotater for hver alpha, og ikke slett historikk.

## SQLite og midlertidige testfiler

- `with sqlite3.connect(...)` avslutter bare transaksjonen, ikke
  forbindelsen. Bruk `contextlib.closing`, eksplisitt `close()` i
  `finally` eller en eksisterende livssyklushjelper i kode og tester.
  Bevar commit/rollback med separat transaksjonskontekst ved skriving.
- Lukk alle databaseforbindelser før sletting, erstatning eller opprydding
  av midlertidige mapper. Regresjonstester skal verifisere lukking, ikke
  basere seg på garbage collection eller ignorere WinError 32.

## Publiserbar dokumentasjon og syntetiske eksempler

- Repoet dokumenterer varige funksjonskrav, arkitektur, beslutninger, kjente
  begrensninger, versjonshistorikk og akseptansekriterier. Reelle kommunenavn,
  systemnavn, uttrekksperioder, aggregerte tellinger, feiltall og tekniske
  avvik kan brukes etter konkret publiseringsvurdering. De er ikke i seg
  selv sensitive; kombinasjoner som kan identifisere personer eller røpe
  taushetsbelagt innhold, skal ikke publiseres.
- Ikke publiser sensitive eller taushetsbelagte personopplysninger,
  identifiserende arkivinnhold, reelle saks-/dokumentreferanser som røper
  slike opplysninger, tilgangsopplysninger eller unødvendige private
  personidentifikatorer. Offentlige faglige referanser og organisasjonsnavn
  beholdes. Reelle uttrekksdata skal ikke brukes som ukritiske test-fixtures.
- Foretrekk konstruerte datasett for reproduserbare tester. Fiktivt innhold
  med reelle kommunenavn er tillatt når det er tydelig at innholdet er
  fiktivt. Skill syntetiske tall, regneeksempler og faktiske målinger;
  oppdiktede tall er ikke verifiserte testresultater.
- Gjennomgå tekst, skjermbilder, vedlegg, logger og rapporter før commit.
  Office-filer kontrolleres også for skjulte egenskaper, koblinger,
  kommentarer, egendefinert XML og andre metadata. Bruk syntetiske
  brukernavn i eksempler og regresjonstester.
- Behold historiske testutfall, testnavn, datoer, summer og feilmeldinger.
  Unødvendige lokale brukernavn i filstier kan anonymiseres uten å endre
  utfallet. Testløperen redigerer slike brukernavn i publiserbar
  Markdown-utskrift, ikke i original konsollutskrift eller arkivevidens.
- Ved dokumentasjonsdelta: les faktisk pushet versjon, bevar krav og
  historikk, vurder konkrete eksempler og kontroller diff før levering.
  Ikke omskriv Git-commits eller påstå at tidligere publiserte data er
  permanent fjernet. Historikkopprydding krever særskilt beslutning.

## Generelt GUI-prinsipp (GUI-057)

- Enkeltklikk markerer og viser detaljer; dobbeltklikk på en rad med
  entydig navigasjonsmål åpner eksisterende relevant arbeidsflate.
  Bruk stabil raddata (også ved sortering) og korrekt jobb, omfang og
  rapportrevisjon. Behold sikker retur. Radaktivering starter ikke ny
  kontroll, endrer ikke faglig status og erstatter ikke redigerings- eller
  avkryssingshandlinger. Ved sperre gi synlig forklaring. Se
  `docs/gui/DETALJNAVIGASJON-OG-INNSYN.md`.

- Prioriter viktige knapper eksplisitt: **Forrige og Neste har alltid
  samme navigasjonsfarge i aktiv fargeprofil**, også nivånavn, sidebytte,
  søketreff, Fortsett og retur til arbeidsflaten. Skoggrønn profil bruker
  blått; øvrige profiler velger en kontrasterende nav-farge, også
  ved endring i Setup. Lagre og neste er en egen lagringshandling.
  Ordinære knapper følger tema; rød reservert destruktive handlinger.
  Behold tekst, fokus, deaktivert tilstand og ordinære skriftmål.
  Ingen funksjons- eller standardhandlingsendring på grunn av farge.
  Gjenbruk `gui_qt/action_priority_v031_a20.py`; ikke match knappetekst.
  PUID og sentrale spesialistinnganger samt knapper som returnerer til
  faktisk foregående arbeidsflate får samme navigasjonsrolle. Bruk
  norsk, kontekstriktig returtekst; Avbryt lesing er ikke navigasjon.

- Alle vinduer og tabeller dimensjoneres etter innhold, skjerm/DPI og
  viktigste kontroller. Full dato/klokkeslett, kompakte høyrejusterte
  tall, lesbar status og ledig bredde til lang sti/tekst. Full verdi
  tilgjengelig selv ved avkorting; rullefelt på små skjermer.
- Førstevisning autojusteres; eksplisitte lokale brukerjusteringer av
  kolonner, splitter og geometri skal respekteres, huskes og kunne
  tilbakestilles. Ingen layoutendring må endre valg eller utløse lagring
  av fagdata. Gjenbruk felles mekanismer fremfor lokale særregler.
- Indeks-/ressursvinduer skal være ikke-modale med én autoritativ
  operasjonskjede; behold separat, uendret jobbvalg og lesetilgang,
  verifisering, sikker avbruddshåndtering og vern mot konkurrerende
  skriving. Test med native Qt, ikke bare statiske kodesjekker.
- Bruk felles skrivebeskyttet filinnsyn for dokumenter, rapporter og
  evidens. Ekstern programåpning skal få en verifisert lokal kopi med
  eksplisitt valg, aldri en originalsti eller ukjent kjørbar fil.
  Skill lagret attest fra hash beregnet ved åpning. Vis ukjent indeks-
  dekning som ukjent, og bevar forrige utfall ved nytt indeksforsøk.
- Kontrolldekning skal skille faktisk utførelse, rapportert utfall,
  referansekatalog, anvendelighet og faglig beslutning. Kjøringsidentitet
  og eksakt individuell evidenshash må vises; eldre versjonsreferanser
  er sammenligninger, aldri ekstra observasjoner. Ingen endret original
  KDRS/XSD uten dokumentert QA-beslutning.
- Følg åpne akseptansepunkter i `docs/plans/GUI-TODO.md`; ikke marker
  generell GUI-paritet eller Windows-akseptanse uten faktisk test.

## Entydig navnekonvensjon for leveranser

- Alle separat leverte Markdown-filer, ZIP-filer og andre leveranseartefakter
  skal ha korte, entydige navn med produkt, versjon eller dato/tid og formål.
- Ved kjent programversjon: `DWM_v0.3.0-a15_delivery.md` eller
  `DWM_v0.3.0-a15_delta.zip`. Bruk `-r02` ved revidert leveranse innen
  samme versjon, ikke utydelige navn eller automatiske `(1)`-suffikser.
- Før versjonsnummer er bestemt: `DWM_20261211-1232_plan.md`
  (lokal tid), eventuelt revisjonsnummer ved behov. Ingen automatisk
  programversjonsøkning for dokumentasjon.
- Kanoniske repo-filer som `AGENTS.md`, `CHANGELOG.md` og
  `docs/plans/GUI-TODO.md` beholder sine faste stier i repo/delta.
  Identifiser separat leverte kopier med versjon/dato i leveransenavnet.
- Ikke lever tidligere filer på nytt bare for å endre navnet.
- **Én aktuell leveranse om gangen.** Når brukeren har committet og pushet en
  alpha, er den avsluttet. Rettelser videreføres i den aktive eller neste
  alpha, ikke som parallelle deltaer for tidligere versjoner. Ved revisjon
  før commit leveres én samlet delta mot sist bekreftede commit, med alle
  rettelser inkludert, som erstatter tidligere leveranser av samme alpha.
  Testutskrift fra en eldre versjon endrer ikke avtalt versjonsgrunnlag.

## Store indeksgrunnlag og delbar teknisk diagnostikk

- Skill samlet kapasitetsgrense fra sikkerhetsgrense per verdi, sti og
  dybde. Ikke omgå ressurs- eller integritetskontroller for store uttrekk.
  Bruk avgrenset staging, verifiser fullstendighet før publisering og
  bevar tidligere gyldig evidens. Delvis staging er ikke et verifisert
  checkpoint. Skille mellom teknisk kjørestatus og faglig godkjenning.
- Teknisk diagnostikk som kan deles utenfor Work skal rekonstrueres fra
  et eksplisitt tillattfeltskjema med validerte verdityper og faste
  kategorier, ikke anonymisering av rå logger. Ikke inkluder arkivinnhold,
  rå unntak, dynamiske stier eller jobb-/objektidentifikatorer. Syntetiske
  markørtester skal kontrollere også nøstede felt. Eksport må være lokal
  med brukerens kontroll før deling, aldri automatisk oversending.

## Obligatorisk format for foreslått Git commit-tekst

- Foreslå alltid **én kort, konkret og innholdsrik beskrivende setning på norsk**.
- **Maks 72 tegn totalt på én linje**, inkludert alle mellomrom og
  versjonsnummeret. Prioriter hovedendringen; øvrige detaljer hører hjemme
  i endringsloggen eller releasenotatene.
- **Versjonsnummeret plasseres sist**, med format `vX.Y.Z-aN` for alpha eller
  `vX.Y.Z` for ferdig release. Ingen tekst eller skilletegn etter versjonsnummeret.
- **Ingen versjonsprefiks** som `vX.Y.Z-aN:` og ingen `feat:`, `fix:` eller annen
  kategoriprefiks, med mindre brukeren uttrykkelig ber om en annen form.
- Beskriv faktiske tekniske/funksjonelle endringer. Unngå tomme innledninger som
  "Denne versjonen inneholder" eller annet fyllstoff.
- Før en commit-tekst foreslås skal AI lese denne regelen, telle tegnene
  (selve commit-teksten, ikke Git-kommandoen eller anførselstegnene) og
  forkorte teksten dersom den overskrider grensen. Kontroller også øvrige
  formatkrav. Brukeren utfører fortsatt selve commit og push.

Eksempel:

`Utvidet Noark-kravregister og XPath-kontroller v0.2.1-a8`

### Varig prinsipp for faglig inngang og KS

- Bruk eksisterende Work- og KS-registre samt eksakt identitet og
  rapportrevisjon i alle faglige inngangsoversikter. Skille mellom
  deklarerte og observerte perioder, teknisk status og direkte
  vurdering; aldri arve depotvedtak eller fordele uentydige funn.
- Filter, nivåvalg og anbefalt neste handling skal ikke skrive fagdata.
  Bevar ulagrede vurderinger ved navigasjon og oppdater kildebundet
  visning etter registrering i etablert editor.


### Varig rapport- og beslutningsprinsipp

- Forhåndsvis faktisk rapportpakke med alle sider og valgte vedlegg.
  Eksporter samme bytes etter verifisering av manifest og faglig revisjon;
  endret grunnlag eller valg krever ny forhåndsvisning. Ikke overskriv mål.
- Ny rapport skal være ett innholdsbasert faglig produkt; ikke styr
  profil, LEGO-moduler, faglig utvalg eller format etter mottaker.
  Arkivskaper, arkiveier, arkivdepot og utførende tester/elarkivar/rådgiver
  er rapportkontekst. HTML alltid; andre formater uavhengige valg.
  Bevar eldre rapporter og lesbarhet av historiske profiler/vurderinger.
  Innholdsvalg er ikke anonymisering: kontroll av skjerming, rå tekniske
  data, eventuell deling og journalføring er menneskelig ansvar.
- Arkiveiers innholdskontroll, KS-innstilling og formell depotbeslutning
  er separate handlinger. Registrer faktisk korrespondanse med kilde,
  kontakt og journalreferanse; ikke utgi lokal bruker for arkiveiers signatur.
  Formell beslutning krever uttrykkelig valg, myndighet, journalreferanse,
  begrunnelse og vilkår ved forbehold. Bruk eksisterende rapportbundne
  registre; ingen ny teknisk status eller automatisk aksept.


### Varige prinsipper for skriftstørrelse og diskregister

- Behold SIARD-lik global A−/A+/A0 og Ctrl-snarveier i begge Qt-modi,
  per-bruker preferanse uavhengig av jobbliste/Work. Skaler fra opprinnelig
  størrelse, ikke kumulativt; skill lokal rapportzoom og tema. Test nye
  og åpne vinduer, DPI, fast dimensjonering og brukerens tabellbredder.
- Diskbokstav, label og serienummer alene er aldri permanent volumidentitet.
  Ukjent identitet blokkerer automatisk kobling; klientlokal mapping og
  fysisk identitet holdes adskilt. Bekreft på tvers av klienter eksplisitt,
  ikke overskriv eksisterende mapping, Source, Work eller historikk.
  Inventer/hash bare uttrykkelig, behold resultater og logg feil.


### Varig fysisk overføringskontrakt

- Fysisk arbeidsområde er en separat rolle, ikke automatisk DWM Work.
  Registrering av eksisterende mappe er ikke verifisering eller godkjenning.
  Bruker velger kilde, formål/profil, mål og utvalg eksplisitt.
- Lag frosset manifest og kontrollert kapasitet før kopiering. Kontroller
  kilde/mål/Work og reparse-/aliasforhold og ikke overskriv publiserte
  filer. Avbrudd og enkeltfilfeil skal ha sporbarhet og nytt forsøk må
  gjenverifisere før gjenbruk. Robocopy-returkode, kopiert byteinnhold,
  antivirus, bevaringsgodkjenning og teknisk kontroll er separate.
- Før operasjonsstatus, faktisk forsøks-ID og integritetsgrunnlag i
  overføringslogg/manifest og PREMIS etter eksisterende kontrakt.
  Knytt til varig jobb-UID og Work kun når eksplisitt valgt og verifisert.
  Ikke endre jobbens kontrollstatus, Source eller tidligere historikk.

### Work og periodiske GUI-oppdateringer (a26)

- Kopiert kildeevidens alene er ikke verifisert jobbidentitet. Foreløpig
  Work-gjenbruk krever eksplisitt bekreftelse og dokumentert binding; aldri
  overskriv kanoniske jobbdata eller kontrollresultater ved nyregistrering.
- Avgrens mappeundersøkelser, unngå automatisk filsystemovervåking på
  nettverksdisk for resultatnettlesing og ikke skjul feil globalt.
  Periodisk GUI-oppdatering skal ikke slå samme kontroll av og på;
  endre bare faktisk status og respekter aktive operasjoner.
- Eksternt registrert resultat er ikke en DWM-utført operasjon.
  Bruk eksplisitt grunnlag, og behold mottak, karantenefrigivelse,
  AV-kontroll og faglig godkjenning som separate tilstander.


### Stabil GUI og individuell flerjobbregistrering

- Én ansvarlig per periodisk knappesynlighet, tekst og sikkerhetsbeslutning.
  Skille valgt jobb fra batchens samlede kjørbarhet; ikke bruk en annen
  jobbs tilstand til å beregne knappestatus. Unngå identiske setter-kall,
  og stabiliser geometri relativt til aktiv skrift/DPI. Regresjoner skal
  inkludere gjentatt identisk oppdatering og blandet ferdig/ufullført liste.
- Flerjobbsøk skal vise eksakt Source og Work-valg før bekreftelse.
  Neste ledige mappe er et forslag, ikke reservasjon. Gjenbruk krever
  kanonisk Work-identitet og samsvarende Source; sjekk igjen ved import.
  Ingen automatisk ny kontroll ved gjenbruk eller omskriving av evidens.
- Profil-/ressursmåling skal aldri automatisk endre kjøregrenser eller
  godkjenne en preflight. Ubekreftet kapasitet vises som ukjent.

### Stabil oppstart og ressursgrunnlag (a29)

- Avklar den første jobblistelagringen før ressursgodkjenning. Egen
  kontrollert lagring skal ikke feilrapporteres som endret Source.
  Sammenlign konkrete felt, hold jobb-UID/utkastidentitet og kjøreplan
  adskilt fra lagringssti, og la aldri tidligere anslag erstatte preflight.
- En mappes tidsstempel alene er ikke bevis på endret filinnhold.
  Ressursanslag kan gjenbrukes ved bekreftet fysisk rotidentitet,
  relevant medlemskap og uendrede individuelle signaturer.
  Ikke svekk evidens-, kopierings-, rapport- eller indeksintegritetskontroller.
- Godkjenn nytt grunnlag eksplisitt etter reell endring; ikke send ulike
  jobber gjennom en tidligere startforespørsel. Vis valgt Work fremfor
  nytt forslag; en visningsetikett er ikke godkjenning av Work.
