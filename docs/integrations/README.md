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

For DWM-integrasjonen er `app/dakm_consumer/` identisk med DAKM a5-kildecommit
`bee02952432d45c209c1c1c4563350d918b5a733` (`dakm_consumer/__init__.py` og
`dakm_consumer/contract.py`). Standardbibliotek; ingen Excel-/ODS-avhengighet
i DWM. Pakkeformat: `bundle_schema_version=1`. Se
[Consumer API](https://github.com/IKAMR/digital-archive-knowledge-base/blob/bee02952432d45c209c1c1c4563350d918b5a733/docs/CONSUMER-API.md).
Ingen rapportgenerator, test-ID-visning eller fullstendig Noark-kravdekning
innføres med denne integrasjonen. Avklar kildekodens og fagtekstenes
lisensvilkår før offentlig distribusjon.

[← Teknisk dokumentasjon](../README.md)
